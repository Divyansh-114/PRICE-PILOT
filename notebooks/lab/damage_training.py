"""Small detector comparison with validation-only checkpoint and threshold selection."""
from pathlib import Path

import numpy as np
import torch
from torchmetrics.detection.mean_ap import MeanAveragePrecision
from torchvision.models.detection import fasterrcnn_mobilenet_v3_large_320_fpn, ssdlite320_mobilenet_v3_large

from damage import summarize

ARCHITECTURES = {
    'SSDLite': ssdlite320_mobilenet_v3_large,
    'Faster R-CNN MobileNetV3': fasterrcnn_mobilenet_v3_large_320_fpn,
}


def build_detector(name, classes):
    kwargs = {'score_thresh':.01,'detections_per_img':100} if name=='SSDLite' else {
        'box_score_thresh':.01,'box_detections_per_img':100,'min_size':320,'max_size':320}
    return ARCHITECTURES[name](weights=None, weights_backbone=None, num_classes=classes+1, **kwargs)


@torch.inference_mode()
def evaluate(model, loader, device, labels):
    model.eval()
    metric=MeanAveragePrecision(box_format='xyxy',iou_type='bbox',class_metrics=True)
    predictions, targets = [], []
    for images, rows in loader:
        batch=[{key:value.cpu() for key,value in item.items()} for item in model([image.to(device) for image in images])]
        metric.update(batch,list(rows)); predictions.extend(batch); targets.extend(rows)
    result=metric.compute()
    return {'map':float(result['map']), 'map50':float(result['map_50']),
            'per_class_ap':{labels[int(cls)-1]:float(ap) for cls,ap in zip(result['classes'].flatten(),result['map_per_class'].flatten())}}, predictions, targets


@torch.no_grad()
def validation_loss(model, loader, device):
    model.train()
    for layer in model.modules():
        if isinstance(layer, (torch.nn.modules.batchnorm._BatchNorm,torch.nn.Dropout)):
            layer.eval()
    losses=[]
    for images, rows in loader:
        target=[{key:value.to(device) for key,value in row.items()} for row in rows]
        losses.append(float(sum(model([image.to(device) for image in images],target).values())))
    return float(np.mean(losses))


def fit(name, learning_rate, loaders, labels, output, epochs, patience, seed, device):
    torch.manual_seed(seed)
    model=build_detector(name,len(labels)).to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=learning_rate,weight_decay=.0001)
    scheduler=torch.optim.lr_scheduler.CosineAnnealingLR(optimizer,T_max=epochs)
    prefix=output/f'{name.split()[0].lower()}-{learning_rate:g}'
    best=Path(str(prefix)+'.best.pt')
    latest=Path(str(prefix)+'.resume.pt')
    history=[]; best_ap=-1.; stale=0
    if latest.is_file():
        saved=torch.load(latest,map_location=device,weights_only=True)
        model.load_state_dict(saved['model']); optimizer.load_state_dict(saved['optimizer'])
        scheduler.load_state_dict(saved['scheduler']); history,best_ap,stale=saved['history'],saved['best_ap'],saved['stale']
        torch.set_rng_state(saved['cpu_rng'].cpu()); torch.cuda.set_rng_state(saved['gpu_rng'].cpu())
    for epoch in range(len(history)+1,epochs+1):
        if stale>=patience:
            break
        losses=[]
        model.train()
        for images, targets in loaders['train']:
            targets=[{key:value.to(device) for key,value in row.items()} for row in targets]
            optimizer.zero_grad(set_to_none=True)
            loss=sum(model([image.to(device) for image in images],targets).values())
            if not torch.isfinite(loss):
                raise RuntimeError('Detection loss became nonfinite.')
            loss.backward(); optimizer.step(); losses.append(float(loss.detach()))
        scheduler.step()
        metrics,_,_=evaluate(model,loaders['validation'],device,labels)
        history.append({'epoch':epoch,'training_loss':float(np.mean(losses)),
                        'validation_loss':validation_loss(model,loaders['validation'],device), 'validation_map':metrics['map']})
        if metrics['map']>best_ap:
            temporary=Path(str(best)+'.tmp'); torch.save(model.state_dict(),temporary); temporary.replace(best)
            best_ap=metrics['map']; stale=0
        else:
            stale+=1
        temporary=Path(str(latest)+'.tmp')
        torch.save({'model':model.state_dict(),'optimizer':optimizer.state_dict(),'scheduler':scheduler.state_dict(),
                    'history':history,'best_ap':best_ap,'stale':stale,'cpu_rng':torch.get_rng_state(),
                    'gpu_rng':torch.cuda.get_rng_state()},temporary)
        temporary.replace(latest)
        print(f'{name} lr={learning_rate:g} epoch={epoch} validation mAP={metrics["map"]:.4f}',flush=True)
    model.load_state_dict(torch.load(best,map_location=device,weights_only=True))
    validation,pred,target=evaluate(model,loaders['validation'],device,labels)
    curve=[{'threshold':float(threshold),**summarize(pred,target,threshold,labels)[0]}
           for threshold in np.linspace(.10,.85,16)]
    point=max(curve,key=lambda point:(point['f1'],point['threshold']))
    return {'architecture':name,'learning_rate':learning_rate,'validation':validation,'validation_curve':curve,
            'threshold':point['threshold'],'checkpoint':str(best),'history':history}
