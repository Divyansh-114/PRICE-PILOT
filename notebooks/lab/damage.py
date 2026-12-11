"""COCO preparation and held-out detection diagnostics for the Colab workflow."""
import hashlib
import json
import zipfile
from collections import Counter, defaultdict

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from sklearn.model_selection import GroupShuffleSplit

from diagnostics import save


def polygon_box(segments, width, height):
    vertices = np.asarray([point for polygon in segments for point in polygon],dtype=float).reshape(-1,2)
    if len(vertices)<3 or not np.isfinite(vertices).all():
        raise ValueError('Each polygon requires at least three finite points.')
    left, top = vertices.min(axis=0).clip([0,0],[width,height])
    right, bottom = vertices.max(axis=0).clip([0,0],[width,height])
    if left >= right or top >= bottom:
        raise ValueError('Polygon does not have a valid image bounding box.')
    return [float(left),float(top),float(right-left),float(bottom-top)]


def prepare_coco(source, destination, seed=42):
    """Split an unsplit authorized ZIP without extracting arbitrary archive paths."""
    with zipfile.ZipFile(source) as archive:
        document=json.loads(archive.read('annotations.json'))
        images={row['id']:row for row in document['images']}
        if len(images)!=len(document['images']) or len(images)<30:
            raise ValueError('Provide at least 30 annotated or explicitly intact images with unique IDs.')
        annotations=defaultdict(list)
        for row in document['annotations']:
            if row['image_id'] not in images:
                raise ValueError('Annotation references an unknown image.')
            image=images[row['image_id']]
            if not row.get('bbox'):
                row['bbox']=polygon_box(row['segmentation'],image['width'],image['height'])
            annotations[row['image_id']].append(row)
        seen, groups, retained = {}, [], []
        for row in sorted(images.values(),key=lambda row:row['id']):
            name=row['file_name']
            if name.startswith('/') or '\\' in name or any(part in ('.','..','') for part in name.split('/')):
                raise ValueError('Image paths must be relative ZIP paths.')
            vehicle=str(row.get('vehicle_id') or '').strip().casefold()
            if not vehicle:
                raise ValueError('Provide stable pseudonymous vehicle_id values for all images.')
            if row['id'] not in annotations and not row.get('intact') is True:
                raise ValueError('A negative image must explicitly have intact=true.')
            checksum=hashlib.sha256(archive.read(name)).hexdigest()
            signature=sorted((item['category_id'],*item['bbox']) for item in annotations.get(row['id'],[]))
            if checksum in seen:
                if seen[checksum]!=(vehicle,signature):
                    raise ValueError('Duplicate image bytes have conflicting vehicle IDs or labels.')
                continue
            seen[checksum]=(vehicle,signature)
            retained.append(row); groups.append(vehicle)
        classes={row['id'] for row in document['categories']}
        groups=np.asarray(groups)
        for attempt in range(100):
            train, hold=next(GroupShuffleSplit(n_splits=1,test_size=.30,random_state=seed+attempt)
                              .split(groups,groups=groups))
            val_offset,test_offset=next(GroupShuffleSplit(n_splits=1,test_size=.5,random_state=seed+100+attempt)
                                        .split(hold,groups=groups[hold]))
            indices={'train':train,'validation':hold[val_offset],'test':hold[test_offset]}
            splits={name:[retained[i] for i in offsets] for name,offsets in indices.items()}
            if all({ann['category_id'] for row in part for ann in annotations.get(row['id'],[])}==classes
                   and any(row['id'] not in annotations for row in part) for part in splits.values()):
                break
        else:
            raise ValueError('Unable to build group-disjoint splits with every class and intact images. Add more vehicles.')
        with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED) as result:
            for name, part in splits.items():
                result.writestr(name+'.json',json.dumps({'categories':document['categories'],'images':part,
                                'annotations':[ann for row in part for ann in annotations.get(row['id'],[])]}))
                for row in part:
                    result.writestr(row['file_name'],archive.read(row['file_name']))
    return {'source_images':len(images),'duplicates_removed':len(images)-len(retained),
            'splits':{name:{'images':len(part),'vehicles':len({row['vehicle_id'] for row in part}),
                            'class_boxes':dict(Counter(str(ann['category_id']) for row in part
                                for ann in annotations.get(row['id'],[])))} for name,part in splits.items()}}


def overlap(box, boxes):
    intersection=np.maximum(0,np.minimum(box[2:],boxes[:,2:])-np.maximum(box[:2],boxes[:,:2])).prod(axis=1)
    area=(box[2:]-box[:2]).prod()+(boxes[:,2:]-boxes[:,:2]).prod(axis=1)-intersection
    return np.divide(intersection, area, out=np.zeros_like(intersection), where=area>0)


def summarize(predictions, targets, threshold, labels, class_aware=True):
    """Match in descending confidence, one prediction per GT, at IoU >= .50."""
    n=len(labels)
    matrix=np.zeros((n+1,n+1),dtype=int)
    intact=false_alarm=0
    matched=[]; outcomes=[]
    for prediction,target in zip(predictions,targets):
        p={key:np.asarray(value) for key,value in prediction.items()}
        t={key:np.asarray(value) for key,value in target.items()}
        eligible=np.flatnonzero(p['scores']>=threshold)
        eligible=eligible[np.argsort(-p['scores'][eligible],kind='stable')]
        remaining=np.ones(len(t['labels']),dtype=bool)
        correct=wrong=0
        for i in eligible:
            label=int(p['labels'][i])-1
            candidates=np.flatnonzero(remaining & (t['labels']==label+1 if class_aware else True))
            scores=overlap(p['boxes'][i],t['boxes'][candidates])
            if len(scores) and scores.max()>=.50:
                best=int(scores.argmax()); target_id=candidates[best]; remaining[target_id]=False
                true_class=int(t['labels'][target_id])-1
                matrix[true_class,label]+=1
                if true_class==label:
                    matched.append(float(scores[best])); correct+=1
            else:
                matrix[n,label]+=1; wrong+=1
        missing=t['labels'][remaining]-1
        np.add.at(matrix,(missing,np.full(len(missing),n)),1)
        if len(t['labels'])==0:
            intact+=1; false_alarm+=int(bool(len(eligible)))
        outcomes.append((correct,wrong,len(missing)))
    def metrics(tp,fp,fn):
        return {'precision':tp/max(1,tp+fp),'recall':tp/max(1,tp+fn),'f1':2*tp/max(1,2*tp+fp+fn),
                'tp':int(tp),'fp':int(fp),'fn':int(fn)}
    diagonal=np.diag(matrix)[:n]; fp=matrix[:,:n].sum(axis=0)-diagonal; fn=matrix[:n,:].sum(axis=1)-diagonal
    total=metrics(int(diagonal.sum()),int(fp.sum()),int(fn.sum()))
    total.update(per_class={label:metrics(int(a),int(b),int(c)) for label,a,b,c in zip(labels,diagonal,fp,fn)},
                 mean_matched_iou=float(np.mean(matched)) if matched else None, intact_samples=intact,
                 false_alarm_rate=false_alarm/intact if intact else None)
    return total,matrix,np.asarray(outcomes)


def detection_figures(path, history, curves, matrix, labels, dataset, predictions, targets, outcomes, threshold, per_class_ap):
    figure,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for key in ('training_loss','validation_loss'):
        axes[0].plot([row['epoch'] for row in history],[row[key] for row in history],label=key.replace('_',' '))
    axes[0].legend(); axes[0].set(xlabel='Epoch',ylabel='Detection loss')
    axes[1].plot([row['epoch'] for row in history],[row['validation_map'] for row in history],label='validation mAP')
    axes[1].set(xlabel='Epoch',ylabel='mAP @ 50:95'); axes[1].legend()
    save(path,'training_curves',figure)
    figure,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for metric in ('precision','recall','f1'):
        axes[0].plot([row['threshold'] for row in curves],[row[metric] for row in curves],label=metric)
    axes[0].legend(); axes[0].set(xlabel='Confidence threshold',ylim=(0,1.02))
    axes[1].plot([row['recall'] for row in curves],[row['precision'] for row in curves],marker='.')
    axes[1].set(xlabel='Recall',ylabel='Precision',xlim=(0,1.02),ylim=(0,1.02))
    save(path,'precision_recall_and_f1',figure)
    figure,axis=plt.subplots(figsize=(8,7),layout='constrained')
    axis.imshow(matrix,cmap='Purples'); names=[*labels,'Background']
    axis.set(xticks=range(len(names)),yticks=range(len(names)),xticklabels=names,yticklabels=names,
             xlabel='Predicted category',ylabel='Ground truth category')
    axis.tick_params(axis='x',rotation=32)
    for index,value in np.ndenumerate(matrix):
        axis.text(index[1],index[0],str(value),ha='center',va='center',color='white' if value>matrix.max()/2 else '#211746')
    save(path,'confusion_matrix_iou50',figure)
    figure,axis=plt.subplots(figsize=(8,5)); axis.barh(list(per_class_ap),list(per_class_ap.values()),color='#6548c4')
    axis.set(xlabel='Held-out AP @ 50:95',xlim=(0,1.02)); save(path,'average_precision_by_class',figure)
    selections={'successful_detection':outcomes[:,0]>0,'missed_detection':outcomes[:,2]>0,
                'false_positive':outcomes[:,1]>0}
    for name,criterion in selections.items():
        if not criterion.any():
            continue
        index=int(np.flatnonzero(criterion)[0]); image,_=dataset[index]
        figure,axes=plt.subplots(1,2,figsize=(9,5),layout='constrained')
        for axis,entry,title,color in ((axes[0],targets[index],'Ground truth','#19b78a'),
                                       (axes[1],predictions[index],'Predictions','#f65d68')):
            axis.imshow(image.permute(1,2,0)); axis.axis('off'); axis.set_title(title)
            scores=entry.get('scores',np.ones(len(entry['labels'])))
            for box,label,score in zip(entry['boxes'],entry['labels'],scores):
                if score>=threshold:
                    x,y,x2,y2=map(float,box)
                    axis.add_patch(Rectangle((x,y),x2-x,y2-y,fill=False,color=color,linewidth=2))
                    axis.text(x,y,labels[int(label)-1],color='white',bbox={'facecolor':color,'pad':1})
        save(path,name,figure)
