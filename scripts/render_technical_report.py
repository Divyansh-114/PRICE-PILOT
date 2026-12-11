import re
from html import escape
from pathlib import Path

from PIL import Image as Raster
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

root=Path(__file__).resolve().parents[1] / 'reports'
width,height=A4
navy=colors.HexColor('#172443'); violet=colors.HexColor('#5d43bc'); slate=colors.HexColor('#53627b')
styles={
    'cover':ParagraphStyle('cover',fontName='Helvetica-Bold',fontSize=32,textColor=navy,leading=39,spaceAfter=11),
    'h1':ParagraphStyle('h1',fontName='Helvetica-Bold',fontSize=23,textColor=navy,leading=28,spaceBefore=16,spaceAfter=12,keepWithNext=True),
    'h2':ParagraphStyle('h2',fontName='Helvetica-Bold',fontSize=15,textColor=violet,leading=19,spaceBefore=12,spaceAfter=8,keepWithNext=True),
    'h3':ParagraphStyle('h3',fontName='Helvetica-Bold',fontSize=11,textColor=navy,leading=14,spaceBefore=9,spaceAfter=6,keepWithNext=True),
    'body':ParagraphStyle('body',fontName='Helvetica',fontSize=9.5,textColor=navy,leading=14,spaceAfter=7),
    'bullet':ParagraphStyle('bullet',fontName='Helvetica',fontSize=9.4,textColor=navy,leading=13.5,leftIndent=12,firstLineIndent=-9,spaceAfter=5),
    'table':ParagraphStyle('table',fontName='Helvetica',fontSize=8.5,textColor=navy,leading=11),
    'table_head':ParagraphStyle('table_head',fontName='Helvetica-Bold',fontSize=8.5,textColor=colors.white,leading=11),
    'figure':ParagraphStyle('figure',fontName='Helvetica',fontSize=8.5,textColor=slate,leading=12,spaceAfter=9),
}
pdfmetrics.registerFont(TTFont('PilotSans',r'C:\Windows\Fonts\arial.ttf'))
pdfmetrics.registerFont(TTFont('PilotSansBold',r'C:\Windows\Fonts\arialbd.ttf'))
pdfmetrics.registerFontFamily('PilotSans',normal='PilotSans',bold='PilotSansBold')
for style in styles.values():
    style.fontName='PilotSansBold' if style.fontName.endswith('Bold') else 'PilotSans'


def markup(s):
    s=escape(s.replace('’',"'").replace('–','-').replace('—','-').replace('₹','INR '))
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m:f'<link href="{m[2]}" color="#5D43BC">{m[1]}</link>' if m[2].startswith('https://') else m[1], s)
    s=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',s)
    return re.sub(r'`([^`]+)`',r'<font color="#5d43bc">\1</font>',s)


def para(s,key='body'):
    return Paragraph(markup(s),styles[key])


def table(lines):
    rows=[[entry.strip() for entry in line.strip('|').split('|')] for line in lines]
    rows.pop(1)
    proportions={2:[.27,.73],3:[.24,.38,.38],5:[.24,.19,.19,.18,.20]}[len(rows[0])]
    flow=LongTable([[para(cell,'table_head' if i==0 else 'table') for cell in row] for i,row in enumerate(rows)],
                   colWidths=[(width-94)*fraction for fraction in proportions],repeatRows=1,hAlign='LEFT')
    flow.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f3fa')]),
                             ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),
                             ('LINEBELOW',(0,0),(-1,0),.6,violet),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#dce0ec'))]))
    return flow


def read(name, cover=False):
    lines=(root/f'{name}.md').read_text(encoding='utf-8').splitlines()
    content=[]; offset=0
    while offset<len(lines):
        line=lines[offset].strip()
        if line.startswith('|'):
            rows=[]
            while offset<len(lines) and lines[offset].startswith('|'):
                rows.append(lines[offset]); offset+=1
            content.extend([table(rows),Spacer(1,8)])
            continue
        if line.startswith('### '): content.append(para(line[4:],'h3'))
        elif line.startswith('## '): content.append(para(line[3:],'h2'))
        elif line.startswith('# '): content.append(para(line[2:],'cover' if cover else 'h1'))
        elif line.startswith('- '): content.append(para('• '+line[2:],'bullet'))
        elif re.match(r'^\d+\. ',line): content.append(para(line,'bullet'))
        elif line: content.append(para(line))
        offset+=1
    return content


def appendix():
    story=[Spacer(1,14),para('Data and experiment figures','h1'),para('These 300 DPI diagnostic figures were returned by the verified hosted Colab experiment.')]
    labels={
        'feature_and_target_distributions':'Figure 1. Candidate input and advertised-price distributions.',
        'missing_values':'Figure 2. Missing values before and after physical range checks.',
        'correlation_heatmap':'Figure 3. Spearman rank correlations in the candidate cohort.',
        'model_comparison_and_cv':'Figure 4. Validation and grouped cross-validation results.',
        'heldout_predictions_and_residuals':'Figure 5. Held-out prices and residuals.',
        'segment_error_distributions':'Figure 6. Error distributions across categories and price ranges.',
        'learning_curve_and_importance':'Figure 7. Learning curve and permutation importance.',
        'shap_summary':'Figure 8. Tree SHAP global summary for the research candidate.',
        'shap_waterfall':'Figure 9. Tree SHAP local explanation for a held-out listing.',
        'coverage_by_price':'Figure 10. Held-out interval coverage by advertised price band.',
    }
    for name,caption in labels.items():
        path=root/'figures'/'colab'/f'{name}.png'
        with Raster.open(path) as image:
            ratio=image.height/image.width
        figure_width=min(475,310/ratio)
        chart=Image(str(path),width=figure_width,height=figure_width*ratio,hAlign='LEFT')
        from reportlab.platypus import KeepTogether
        story.append(KeepTogether([chart,para(caption,'figure'),Spacer(1,8)]))
    return story


def frame(canvas, document):
    canvas.setFillColor(violet); canvas.rect(0,height-9,width,9,fill=1,stroke=0)
    canvas.setFillColor(slate); canvas.setFont('PilotSans',8)
    canvas.drawString(46,height-32,'PRICE-PILOT 2.0  /  MODEL DEVELOPMENT AND EVIDENCE')
    canvas.setStrokeColor(colors.HexColor('#dce0ec')); canvas.line(46,40,width-46,40)
    canvas.drawString(46,26,'Technical report  /  Archived data and Colab workflows')
    canvas.drawRightString(width-46,26,str(document.page))


story=read('PRICE_PILOT_COMPLETE_ML_REPORT',cover=True)
for name in ('DATASET_ANALYSIS_REPORT','MODEL_COMPARISON_REPORT','PRICE_PREDICTION_REPORT','PREDICTION_INTERVAL_REPORT',
             'DEPRECIATION_REPORT','MODEL_DEPLOYMENT_REPORT'):
    story.extend(read(name))
story.extend(appendix())
doc=SimpleDocTemplate(str(root/'PRICE_PILOT_COMPLETE_ML_REPORT.pdf'),pagesize=A4,title='PRICE-PILOT 2.0 | ML technical report',
                      author='PRICE-PILOT',leftMargin=46,rightMargin=46,topMargin=56,bottomMargin=50)
doc.build(story,onFirstPage=frame,onLaterPages=frame)
