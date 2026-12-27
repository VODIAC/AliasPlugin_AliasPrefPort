import updates
from bridge import assets,export,Path,sys
import ctypes as ct,tkinter as tk
from tkinter import filedialog,messagebox
from tkinterdnd2 import TkinterDnD,DND_FILES,COPY,REFUSE_DROP
from PIL import ImageChops,Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
import threading,queue,os
from ctypes import wintypes as wt
user=ct.windll.user32
user.SetProcessDPIAware()
r=TkinterDnD.Tk()
r.withdraw()
r.title('Alias Pref Port   '+updates.version)
r.iconbitmap(str(assets/'port.ico'))
r.resizable(False,False)
art=Image.open(assets/'design.png').convert('RGB')
logo=Image.open(assets/'ast.png').convert('RGBA')
logo=logo.crop((267,195,990,1039));logo.thumbnail((99,99),Image.Resampling.LANCZOS)
ink='#182449';blue='#295DFA';gray='#637596'
W,H=1452,924
def workarea():
 rect=wt.RECT();user.SystemParametersInfoW(48,0,ct.byref(rect),0)
 return rect.left,rect.top,rect.right-rect.left,rect.bottom-rect.top
left,top,sw,sh=workarea()
scale=min(user.GetDpiForSystem()/192,sw*.94/W,sh*.94/H)*2/3
pad=round(user.GetDpiForSystem()/96*26)
def p(x):return round(x*scale)
c=tk.Canvas(r,highlightthickness=0,bg='#D4E5FF');c.pack(fill='both',expand=True)
r.geometry(f'{p(W)+2*pad}x{p(H)+2*pad}+{left+(sw-p(W)-2*pad)//2}+{top+(sh-p(H)-2*pad)//2}')
src=None;busy=False;over=-1;drag=False;status='';jobs=queue.Queue();resizing=None
DROP_ZONE = -2
DROP_RECT = (72,200,1466,719)
def enabled(n):return not busy and src is not None and ((n==2)==(src.suffix.lower()=='.aps'))
@lru_cache(None)
def font(file,size):
 return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/file),size)
def label(d,xy,t,size,col=ink,f='segoeui.ttf',anchor='mm'):
 d.text(xy,t,font=font(f,size),fill=col,anchor=anchor)
def glass(im,x,y,x2,y2):
 # Stretch the clear edges of the supplied glass texture under dynamic controls.
 area=im.crop((x,y,x2,y2));w,h=area.size
 top=area.crop((0,0,w,3)).resize((w,1));bottom=area.crop((0,h-3,w,h)).resize((w,1))
 strip=Image.new('RGB',(w,2));strip.paste(top);strip.paste(bottom,(0,1))
 im.paste(strip.resize((w,h),Image.Resampling.BILINEAR),(x,y))
base=art.copy()
for box in [(91,67,215,184),(251,85,718,160),(1198,74,1468,121),(465,528,1085,660),(220,782,505,886),(690,782,977,886),(1044,780,1448,887)]:glass(base,*box)
base.paste(logo,(155-logo.width//2,123-logo.height//2),logo)
d=ImageDraw.Draw(base,'RGBA')
label(d,(267,116),'Alias Pref Port',46,ink,'seguisb.ttf','lm')
d.rounded_rectangle((585,95,704,144),25,fill=(151,188,255,84),outline=(255,255,255,130),width=2)
label(d,(644,118),updates.version,29,'#517FE7','seguisb.ttf')
boxes=[(73,757,528,912),(550,757,995,912),(1016,757,1466,912)]
# Reuse the supplied document glyph for the reverse conversion.
def glyph(src):
 tile=art.crop((src-7,786,src+90,881))
 r1,_,b1=tile.split()
 mask=ImageChops.subtract(b1,r1).point(lambda v:min(255,max(0,(v-21)*12)))
 mask=mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1))
 return tile,mask
tile,mask=glyph(599)
base.paste(tile,(1055,786),mask)
# Extend the glass texture into the corners, leaving clipping to DWM.
for x,y in [(43,51),(1445,51),(43,925),(1445,925)]:
 for i in range(50):
  row=y+i
  dy=49-i if y==51 else i
  cut=round(50-(2500-dy*dy)**.5)
  if cut:
   a=43 if x==43 else 1495-cut
   sample=a+cut if x==43 else a-1
   base.paste(base.getpixel((sample,row)),(a,row,a+cut,row+1))
def render():
 im=base.copy();d=ImageDraw.Draw(im,'RGBA')
 if over==8:d.rounded_rectangle((1190,63,1274,129),16,fill=(255,255,255,115))
 d.line((1218,88,1232,102,1246,88),ink,5,joint='curve')
 for i,x in enumerate((1333,1434)):
  active=over==i+4
  if active:d.rounded_rectangle((x-42,63,x+42,129),16,fill='#DC3545' if i==1 else (255,255,255,115))
  col='white' if active and i==1 else '#101827'
  if i==0:d.line((x-12,95,x+12,95),col,3)
  if i==1:
   for a in [-1,1]:d.line((x-12,95+a*12,x+12,95-a*12),col,3)
 if drag or (not busy and over in (DROP_ZONE,3)):
  d.rounded_rectangle(DROP_RECT,50,outline=blue if drag else (91,146,255,190),
                      width=5 if drag else 3,fill=(255,255,255,85 if drag else 60))
 if progress:
  title,done,total,phase=progress
  label(d,(768,554),title,36,ink,'msyhbd.ttc')
  d.rounded_rectangle((381,603,1155,621),9,fill='#BACFF7')
  if total:
   fraction=min(1,done/total)
   d.rounded_rectangle((381,603,381+max(18,round(774*fraction)),621),9,fill=blue)
   detail=f'{fraction:.0%}    {done/1048576:.1f} / {total/1048576:.1f} MiB'
  else:
   pos=381+abs(phase%32-16)*37
   d.rounded_rectangle((pos,603,pos+182,621),9,fill=blue)
   detail=f'已下载 {done/1048576:.1f} MiB' if done else ''
  label(d,(768,646),detail,26,gray,'msyh.ttc')
  label(d,(768,688),'按 Esc 取消更新',24,ink,'msyh.ttc')
 else:
  label(d,(865,564),'松开文件即可载入' if drag else '拖拽文件到此处，或',42,ink,'msyhbd.ttc','rm')
  d.rounded_rectangle((876,538,1070,597),20,fill=(81,138,253,98 if over==3 else 56))
  label(d,(973,564),'点击浏览',38,'#143BE3' if over==3 else blue,'msyhbd.ttc')
  t=status or (src.name if src else 'UserPrefs.json / .aps')
  if len(t)>46:t=t[:17]+'…'+t[-24:]
  label(d,(768,622),t,33 if len(t)<32 else 27,'#116F81' if status else gray,'msyh.ttc' if any(ord(x)>255 for x in t) else 'segoeui.ttf')
 for n,(x,y,u,v) in enumerate(boxes):
  on=enabled(n);hot=on and over==n
  if not on:
   d.rounded_rectangle((x,y,u,v),34,fill=(189,202,226,52))
   dx=[123,592,1055][n]
   icon=im.crop((dx,786,dx+97,881))
   tint=Image.blend(icon.convert('L').convert('RGB'),Image.new('RGB',icon.size,'#BBD1F4'),.35)
   im.paste(tint,(dx,786),mask)
  if hot:d.rounded_rectangle((x,y,u,v),34,outline=(91,146,255,190),width=3,fill=(255,255,255,60))
  fg=(blue if hot else ink) if on else '#6E7788'
  a,b=[('2025','2024'),('2024','2023'),('2023','2024')][n]
  for j,(value,cx) in enumerate([(a,x+206),(b,x+364)]):
   label(d,(cx,811),value,41,fg,'segoeuib.ttf')
   if j==0 or n!=0:label(d,(cx+55,800),'−' if value=='2023' else '+',29,fg,'segoeuib.ttf')
   label(d,(cx+5,857),'APS' if value=='2023' else 'JSON',30,gray if on else '#717D92')
  ax=x+295
  d.line((ax-15,815,ax+14,815),fg,4)
  d.line((ax+5,806,ax+15,815,ax+5,824),fg,4,joint='curve')
 for n in (0,1,2):
  d.line((1452+10*n,962,1482,932+10*n),fill=(90,119,168,160),width=3)
 return im.crop((43,51,1495,975))
# Premultiplied BGRA for Windows layered window compositing.
gdi=ct.windll.gdi32
handle=ct.c_void_p
gdi.CreateCompatibleDC.restype=handle
gdi.CreateDIBSection.restype=handle
gdi.SelectObject.restype=handle
gdi.SelectObject.argtypes=[handle,handle]
gdi.DeleteObject.argtypes=[handle]
gdi.DeleteDC.argtypes=[handle]
@lru_cache(3)
def opacity(w,h,radius):
 mask=Image.new('L',(w*4,h*4))
 ImageDraw.Draw(mask).rounded_rectangle((0,0,w*4-1,h*4-1),round(radius*4),fill=245)
 return mask.resize((w,h),Image.Resampling.LANCZOS)
@lru_cache(2)
def shadow(w,h,radius):
 layers=[]
 for blur,offset,strength in [(0.40,0.20,54),(0.10,0.04,35)]:
  m=Image.new('L',(w+2*pad,h+2*pad))
  y=pad+round(offset*pad)
  ImageDraw.Draw(m).rounded_rectangle((pad,y,pad+w-1,y+h-1),round(radius),fill=strength)
  layers.append(m.filter(ImageFilter.GaussianBlur(pad*blur)))
 mask=ImageChops.add(*layers)
 mask.paste(0,(pad,pad,pad+w,pad+h),opacity(w,h,radius))
 # Transparent outer margin does not intercept mouse clicks.
 mask=mask.point(lambda v:0 if v<=2 else v)
 layer=Image.new('RGBA',mask.size,(0,0,0,0));layer.putalpha(mask)
 return layer
def present(frame,target=None):
 w,h=frame.size
 radius=min(47*scale,h/4,w/4)
 frame.putalpha(opacity(w,h,radius))
 layer=shadow(w,h,radius).copy()
 layer.alpha_composite(frame,(pad,pad));frame=layer;w,h=frame.size
 pixels=frame.convert('RGBa').tobytes('raw','BGRa')
 header=(ct.c_int32*10)(40,w,-h,0x200001,0,w*h*4,0,0,0,0)
 ptr=handle()
 bitmap=gdi.CreateDIBSection(None,ct.byref(header),0,ct.byref(ptr),None,0)
 if not bitmap:raise ct.WinError()
 dc=gdi.CreateCompatibleDC(None)
 old=gdi.SelectObject(dc,bitmap)
 try:
  ct.memmove(ptr,pixels,len(pixels))
  blend=(ct.c_byte*4)(0,0,-1,1)
  if not user.UpdateLayeredWindow(target or hwnd,None,None,ct.byref(wt.SIZE(w,h)),handle(dc),ct.byref(wt.POINT(0,0)),0,ct.byref(blend),2):raise ct.WinError()
 finally:
  gdi.SelectObject(dc,old);gdi.DeleteObject(bitmap);gdi.DeleteDC(dc)
def draw():
 if 'hwnd' not in globals():return
 present(render().resize((p(W),p(H)),Image.Resampling.LANCZOS))
 c.config(cursor='size_nw_se' if over==7 else 'watch' if busy else 'hand2' if over>=3 or (over in range(3) and enabled(over)) else '')
def chrome():
 global hwnd
 r.update_idletasks()
 hwnd=user.GetParent(c.winfo_toplevel().winfo_id())
 style=user.GetWindowLongW(hwnd,-16)
 user.SetWindowLongW(hwnd,-16,(style & ~0x00C50000)|0x80000000)
 user.SetWindowPos(hwnd,0,0,0,p(W)+2*pad,p(H)+2*pad,0x36)
 user.SetWindowLongW(hwnd,-20,user.GetWindowLongW(hwnd,-20)|0x80000)
 pref=ct.c_int(1)
 ct.windll.dwmapi.DwmSetWindowAttribute(hwnd,33,ct.byref(pref),4)
 draw()
def resize_move(e):
 global scale
 if resizing is None:return
 x,y,s,limit=resizing
 dx,dy=e.x_root-x,e.y_root-y
 scale=min(limit,max(min(.29,limit),s+(dx*W+dy*H)/(W*W+H*H)))
 user.SetWindowPos(hwnd,0,0,0,p(W)+2*pad,p(H)+2*pad,0x16)
 draw()
def release(e):
 global resizing
 if resizing is not None:
  resize_move(e);resizing=None;hover(e)
def hover(e):
 global over
 x,y=(e.x-pad)/scale+43,(e.y-pad)/scale+51
 n=next((i for i,(l,t,u,b) in enumerate(boxes+[(876,538,1070,597),(1282,51,1383,142),(1383,51,1495,142)]) if l<=x<u and t<=y<b),-1)
 left,top,right,bottom=DROP_RECT
 if n==-1 and left<=x<=right and top<=y<=bottom:
  dx=max(left+50-x,0,x-right+50)
  dy=max(top+50-y,0,y-bottom+50)
  if dx*dx+dy*dy<=2500:n=DROP_ZONE
 if 1182<=x<1282 and 51<=y<142:n=8
 if 1445<=x<=1495 and 925<=y<=975:n=7
 if n!=over:over=n;draw()
def click(e):
 global resizing
 hover(e)
 if over==8 and not busy:
  menu.tk_popup(c.winfo_rootx()+pad+p(1150),c.winfo_rooty()+pad+p(86));return
 if over==7:
  left,top,w,h=workarea()
  resizing=e.x_root,e.y_root,scale,max(scale,min((left+w-r.winfo_rootx()-2*pad)/W,(top+h-r.winfo_rooty()-2*pad)/H))
  return
 if over==4:r.iconify();return
 if over==5:
  if not busy:r.destroy()
  return
 if e.y<pad+p(145):
  user.ReleaseCapture();user.SendMessageW(hwnd,0xA1,2,0);return
 if busy:return
 if over==3:
  name=filedialog.askopenfilename(filetypes=[('Alias Preferences','*.json *.aps')])
  if name:loadfile(name)
 elif over in range(3) and enabled(over):start(over)
def loadfile(path):
 global src,status,over
 if busy:return
 f=Path(path)
 if f.suffix.lower() not in ('.aps','.json') or not f.is_file():
  messagebox.showwarning('输入文件','请选择一个 JSON 或 APS 文件。');return
 src=f;status='';over=-1
 pointer=tk.Event()
 pointer.x=c.winfo_pointerx()-c.winfo_rootx()
 pointer.y=c.winfo_pointery()-c.winfo_rooty()
 hover(pointer)
 if over==-1:draw()
def start(n):
 global busy,status
 busy=True;status='转换中…';draw()
 def worker():
  try:jobs.put(export(n,src))
  except Exception as ex:jobs.put(ex)
 threading.Thread(target=worker,daemon=True).start()
 r.after(60,poll)
def poll():
 global busy,status
 if jobs.empty():r.after(60,poll);return
 result=jobs.get();busy=False
 if isinstance(result,Exception):
  status='';draw();messagebox.showerror('无法转换',str(result) or '偏好文件结构不匹配');return
 path,note,skip=result
 status='已保存  '+(path.name if len(path.name)<34 else '…'+path.name[-33:])
 draw()
 if skip:show_report(path,note,skip)
def highlight(flag):
 global drag,over
 over=-1
 drag=flag and not busy;draw()
 return REFUSE_DROP if busy else COPY
def drop(e):
 highlight(False)
 if busy:return REFUSE_DROP
 files=r.tk.splitlist(e.data)
 if len(files)!=1:
  messagebox.showwarning('输入文件','每次请拖入一个文件。');return REFUSE_DROP
 loadfile(files[0]);return COPY
progress=None
def watch_cancel():
 if not progress or not updates.running:return
 if user.GetForegroundWindow()==hwnd and user.GetAsyncKeyState(27)&0x8000:
  updates.cancel()
  return
 r.after(30,watch_cancel)
def update_status(title='',done=0,total=0,phase=0):
 global progress,busy
 busy=bool(title)
 if title and progress is None:
  c.focus_set()
  r.after(30,watch_cancel)
 progress=(title,done,total,phase) if title else None
 draw()
menu=tk.Menu(r,tearoff=False,font=('Microsoft YaHei UI',10),bg='white')
menu.add_command(label='检查更新 (U)',command=lambda:updates.check(r,lambda:busy,update_status))
ABOUT="""本工具专为 Autodesk Alias 跨版本偏好设置兼容而开发，支持不同版本间UserPreference文件的转换。主要保留了快捷键（Hotkey）、饼菜单（Marking Menu）、工具架（shelves）、快捷菜单（Custom Puck）、工作空间（Work Space）等配置的转换，不再受版本限制。"""
HOW="""拖拽或点击导入 JSON / APS 配置文件，选择对应的版本转换功能即可。转换后的文件将自动保存在源文件所在目录，不覆盖原始文件。
下方三个按钮分别对应2024以上版本的高转低、2024以上版本转2023以下版本、以及23以下转24以上版本。如此就覆盖了所有的版本。"""
def project():
 try:os.startfile(updates.root)
 except OSError as ex:dialog('项目地址',str(ex)+'\n'+updates.root)
REASONS={
 'Workspaces/Active_Markup#1':('切换至标注工作空间','旧版工作空间尚未匹配'),
 'DisplayActiveCurrent':('显示当前对象','同键优先保留多色着色'),
 'CustomPuckOpen':('打开 Custom Puck','旧版缺少对应的按住与松开操作'),
 'GrowSelection':('扩大选择范围','旧版不支持该特殊符号'),
 'ShrinkSelection':('缩小选择范围','旧版不支持该特殊符号'),
 'IncreaseManipulatorScale':('放大操纵器','旧版不支持该特殊符号'),
 'DecreaseManipulatorScale':('缩小操纵器','旧版不支持该特殊符号')}
NAMES={'MinMaxWindow':'最大化或还原视图','WindowLayout/Grid':'网格视图布局','TglEdwins':'切换编辑窗口',
 'SubdivSweep':'细分扫掠','SubdivVisible':'显示细分对象','SubdivInvisible':'隐藏细分对象',
 'SubdivToggleVisibility':'切换细分对象可见性','SurfaceToSubdiv':'曲面转细分',
 'TglAltShiftAction':'切换 Alt + Shift 操作','FocusInputPrompt':'聚焦输入栏','paint_activate':'切换至绘画工作空间'}
def show_report(path,note,issues):
 groups=[[item for item in issues if (item[2]=='skip')==flag] for flag in (True,False)]
 dialog('转换完成',report=(path.name,note.split(' · ')[0],groups))
def dialog(title,msg='',confirm=False,about=False,report=None):
 import re
 compact=title=='检查更新'
 width=804 if about else (540 if confirm else 428) if compact else 790
 if report:
  filename,total,groups=report
  selected=set()
  offsets=[0,0]
  panels={}
  width=932
  choices=[i for i in range(2) if groups[i]]
  table_top=186+len(choices)*58
  headers={}
 right=width//2+78+(87 if confirm else 0) if compact else width-46
 ratio=min(user.GetDpiForSystem()/192,(sw-2*pad)/width,(sh-2*pad)/770)
 body=font('msyh.ttc',24.3 if about else 27)
 rows=[];y=35 if compact else 98 if about else 130
 def paragraph(t,strong=False):
  nonlocal y
  face=font('msyhbd.ttc',28) if strong else body
  for para in t.splitlines():
   line=''
   for token in re.findall(r'[A-Za-z0-9_.]+|.',para):
    if face.getlength(token)>width-110:parts=list(token)
    else:parts=[token]
    for part in parts:
     if face.getlength(line+part)>width-110 and part not in '，。、）':
      rows.append((y,line,face));line='';y+=39 if about and not strong else 43
     line+=part
   rows.append((y,line,face));y+=39 if about and not strong else 43
 paragraph(ABOUT if about else msg)
 if about:
  y+=14;paragraph('使用方法',True);paragraph(HOW)
 height=min(y+136,int((sh-2*pad)/ratio)-10)
 def layout_report():
  panels.clear()
  bottom=179
  for i in choices:
   headers[i]=bottom
   bottom+=58
   if i not in selected:continue
   visible=capacity[i]
   offsets[i]=min(offsets[i],len(groups[i])-visible)
   panels[i]=(bottom,visible)
   bottom+=57+visible*61
  return bottom+126
 if report:
  available=int((sh-2*pad)/ratio)-table_top-120-57*len(choices)
  budget=max(len(choices),available//61)
  capacity={i:0 for i in choices}
  for row in range(max(map(len,groups))):
   for i in choices:
    if budget and row<len(groups[i]):
     capacity[i]+=1
     budget-=1
   if not budget:break
  height=layout_report()
 w,h=round(width*ratio),round(height*ratio)
 win=tk.Toplevel(r);win.withdraw();win.overrideredirect(True);win.transient(r)
 x=max(left,min(left+sw-w-2*pad,r.winfo_rootx()+(r.winfo_width()-w)//2-pad))
 yy=max(top,min(top+sh-h-2*pad,r.winfo_rooty()+(r.winfo_height()-h)//2-pad))
 if report:
  room=round((table_top+119+57*len(choices)+sum(capacity.values())*61)*ratio)
  yy=max(top,min(yy,top+sh-room-2*pad))
 win.geometry(f'{w+2*pad}x{h+2*pad}+{x}+{yy}')
 canvas=tk.Canvas(win,highlightthickness=0);canvas.pack(fill='both',expand=True)
 win.deiconify();win.update();handlewin=user.GetParent(win.winfo_id())
 user.SetWindowLongW(handlewin,-20,user.GetWindowLongW(handlewin,-20)|0x80000)
 result=False;hot=0;scroll=0
 def paint(snapshot=False):
  im=Image.new('RGB',(width,height))
  d=ImageDraw.Draw(im)
  for i in range(height):
   t=i/height
   d.line((0,i,width,i),fill=(int(240-29*t),int(246-18*t),255))
  if not compact:
   size=46 if about else 62
   icon=logo.resize((size,size),Image.Resampling.LANCZOS)
   im.paste(icon,(46,20 if about else 31),icon)
   if about:
    label(d,(108,41),'Alias Pref Port',26,ink,'msyhbd.ttc','lm')
    label(d,(353,43),updates.version,20,blue,'seguisb.ttf')
   else:label(d,(128,59),title,35,ink,'msyhbd.ttc','lm')
   rule=78 if about else 104
   d.line((48,rule,width-48,rule),fill='#C5D7F6',width=2)
  if report:
   def fit(value,limit):
    if body.getlength(value)<=limit:return value
    while value and body.getlength(value+'…')>limit:value=value[:-1]
    return value+'…'
   label(d,(49,143),fit(filename,width-330),26,ink,'msyh.ttc','lm')
   label(d,(width-50,143),'已写入 '+total,24,'#08765D','msyhbd.ttc','rm')
   for i,top in headers.items():
    color=blue if i else '#A45A11'
    d.rounded_rectangle((43,top,width-43,top+51),15,fill='#FFFFFF' if hot==3+i else '#F4F8FF')
    title_text=('项旧版本未收录' if i else '条快捷键未转换')
    label(d,(62,top+24),f'{len(groups[i])} '+title_text,24,color,'msyhbd.ttc','lm')
    label(d,(width-64,top+24),'收起  ∧' if i in selected else '查看详情  ∨',22,blue,'msyh.ttc','rm')
   for section,(start,visible) in panels.items():
    items=groups[section]
    offset=offsets[section]
    title_color=blue if section else '#A45A11'
    for col,heading in zip((52,262,535),('原快捷键','原功能','转换结果与原因')):
     label(d,(col,start+24),heading,22,title_color,'msyhbd.ttc','lm')
    for index,(seq,cmd,state) in enumerate(items[offset:offset+visible]):
     cy=start+80+61*index
     name,reason=REASONS.get(cmd,(NAMES.get(cmd,cmd),'按键格式尚未适配'))
     if state=='check':reason='已写入，旧版模板未收录该命令'
     if state=='old':reason='已保留旧命令名，请检查绑定'
     if state=='tool':reason='已保留引用，缺少工具定义'
     d.line((48,cy-30,width-48,cy-30),fill='#C6D9F7')
     for col,value,limit in [(52,seq.replace('Num+','小键盘 '),215),(262,name,284),(535,reason,400)]:
      label(d,(col,cy),fit(value,limit),22,ink,'msyh.ttc','lm')
    if len(items)>visible:
     label(d,(880,start+24),f'滚动 {offset+1}–{offset+visible}/{len(items)}',19,gray,'msyh.ttc','rm')
  for pos,line,face in rows:
   if compact:
    if 30<=pos-scroll<height-145:d.text((width/2,pos-scroll),line,font=face,fill=ink,anchor='ma')
   elif (90 if about else 120)<=pos-scroll<height-145:d.text((54,pos-scroll),line,font=face,fill=ink)
  if about:label(d,(54,height-65),'Author：61+',28,ink,'msyhbd.ttc','lm')
  elif not compact and y+136>height:label(d,(54,height-65),'滚动查看更多',22,gray,'msyh.ttc','lm')
  for n,txt in ([(2,'取消'),(1,'更新')] if confirm else [(1,'确定')]):
   end=right-(n-1)*174
   d.rounded_rectangle((end-156,height-98,end,height-33),20,fill=('#1745CF' if hot==n else blue) if n==1 else ('#EBF2FF' if hot==n else 'white'))
   label(d,(end-78,height-68),txt,26,'white' if n==1 else ink,'msyhbd.ttc')
  frame=im.resize((w,h),Image.Resampling.LANCZOS)
  if snapshot:return frame
  present(frame,handlewin)
 def toggle(section):
  nonlocal height,h
  import time
  before=paint(True)
  tail=round((height-headers[section]-58-(57+capacity[section]*61 if section in selected else 0))*ratio)
  selected.symmetric_difference_update({section})
  height=layout_report()
  h=round(height*ratio)
  after=paint(True)
  start=time.perf_counter()
  canvas.unbind('<Motion>')
  canvas.unbind('<Button-1>')
  win.unbind('<MouseWheel>')
  def step():
   if not win.winfo_exists():return
   progress=min(1,(time.perf_counter()-start)/0.16)
   current=round(h+(before.height-h)*(1-progress)**3)
   if current==h:
    win.geometry(f'{w+2*pad}x{h+2*pad}')
    win.update_idletasks()
    present(after,handlewin)
    canvas.bind('<Motion>',motion)
    canvas.bind('<Button-1>',press)
    win.bind('<MouseWheel>',wheel)
    return
   source=after if h>before.height else before
   footer=tail
   frame=source.crop((0,0,w,current))
   frame.paste(source.crop((0,source.height-footer,w,source.height)),(0,current-footer))
   present(frame,handlewin)
   win.after(10,step)
  step()
 def done(value):
  nonlocal result
  result=value;win.destroy()
 def motion(e):
  nonlocal hot
  xx=(e.x-pad)/ratio;cy=(e.y-pad)/ratio
  n=next((i+1 for i in range(2 if confirm else 1) if right-156-i*174<=xx<=right-i*174 and height-98<=cy<=height-33),0)
  if report and 43<=xx<=width-43:
   for i,top in headers.items():
    if top<=cy<=top+51:n=3+i
  if n!=hot:hot=n;canvas.config(cursor='hand2' if hot else '');paint()
 def wheel(e):
  nonlocal scroll
  if report:
   pos=(e.y_root-win.winfo_rooty()-pad)/ratio
   for section,(start,visible) in panels.items():
    if start<=pos<start+57+visible*61:
     offsets[section]=max(0,min(len(groups[section])-visible,offsets[section]+(-1 if e.delta>0 else 1)))
     paint()
     break
   return
  scroll=max(0,min(max(0,((y+136-height+42)//43)*43),scroll+(-43 if e.delta>0 else 43)));paint()
 def press(e):
  motion(e)
  if hot>=3:
   toggle(hot-3)
  elif hot:done(hot==1)
 canvas.bind('<Motion>',motion);canvas.bind('<Button-1>',press)
 win.bind('<MouseWheel>',wheel);win.bind('<Escape>',lambda e:done(False));win.bind('<Return>',lambda e:done(True))
 user.SetWindowLongPtrW(handlewin,-8,ct.c_void_p(hwnd))
 win.lift(r);win.update();user.SetWindowLongW(handlewin,-20,user.GetWindowLongW(handlewin,-20)|0x80000);paint();win.grab_set();win.focus_set();win.wait_window()
 return result
messagebox.showinfo=messagebox.showwarning=messagebox.showerror=dialog
messagebox.askyesno=lambda title,msg:dialog(title,msg,True)

menu.add_command(label='项目地址 (P)',command=project)
menu.add_command(label='关于 (A)',command=lambda:dialog('关于',about=True))
menu.bind('<p>',lambda e:menu.invoke(1))
menu.bind('<u>',lambda e:menu.invoke(0))
menu.bind('<a>',lambda e:menu.invoke(2))
c.drop_target_register(DND_FILES)
c.dnd_bind('<<DropEnter>>',lambda e:highlight(True))
c.dnd_bind('<<DropLeave>>',lambda e:highlight(False))
c.dnd_bind('<<Drop>>',drop)
c.bind('<Leave>',lambda e:hover(type('Pointer',(),{'x':-500,'y':-500})()))
c.bind('<Motion>',hover);c.bind('<Button-1>',click)
r.bind_all('<Escape>',updates.cancel)
r.protocol('WM_DELETE_WINDOW',lambda:None if busy else r.destroy())
r.bind('<Map>',lambda e:r.after_idle(chrome) if e.widget==r else None)
c.bind('<B1-Motion>',resize_move)
c.bind('<ButtonRelease-1>',release)
draw();r.deiconify();chrome()
if __name__=='__main__':
 if len(sys.argv)==2:
  if sys.argv[1]=='--smoke':r.after(300,r.destroy)
  else:loadfile(sys.argv[1])
 r.mainloop()










