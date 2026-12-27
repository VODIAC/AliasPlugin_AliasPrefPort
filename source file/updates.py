import os,re,sys,subprocess,threading,queue,tempfile,hashlib,json
from pathlib import Path
from tkinter import messagebox
repo='VODIAC/AliasPlugin_AliasPrefPort'
root='https://github.com/'+repo+'/releases'
from build_version import version
current=tuple(map(int,version[1:].split('.')))
system=Path(os.environ['SystemRoot'])/'System32'
cancelled=threading.Event()
class Cancelled(Exception):
 pass

def cancel(event=None):
 if running:
  cancelled.set()
  return 'break'

def request(url,*opts,progress=None):
 args=[str(system/'curl.exe'),'-fsS','--proto','=https','--proto-redir','=https',
       '--connect-timeout','15','--max-time','180' if progress else '45',
       '--speed-limit','1','--speed-time','25','-A','AliasPrefPort/'+version[1:],*opts,url]
 for attempt in range(2):
  if cancelled.is_set():raise Cancelled()
  with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                        creationflags=subprocess.CREATE_NO_WINDOW) as proc:
   try:
    while True:
     if cancelled.is_set():raise Cancelled()
     try:
      output,error=proc.communicate(timeout=.12)
      break
     except subprocess.TimeoutExpired:
      if progress:progress()
   finally:
    if proc.poll() is None:
     proc.kill()
     proc.communicate()
  if not proc.returncode:return output.decode('utf8')
  if proc.returncode not in (5,6,7,18,28,35,52,55,56):
   raise ValueError(error.decode(errors='replace')[:180])
  if attempt==0 and cancelled.wait(.6):raise Cancelled()
 raise ValueError('连接 GitHub 超时或中断，请检查网络和代理后重试。')

fetch=request
def latest():
 try:
  info=json.loads(fetch('https://api.github.com/repos/'+repo+'/releases/latest'))
  tag=info['tag_name']
 except Cancelled:raise
 except Exception:
  info=None
  url=fetch(root+'/latest','-I','-o','NUL','-w','%{redirect_url}').strip()
  if not url.startswith(root+'/tag/'):raise ValueError('未找到正式 Release')
  tag=url.split('/')[-1]
 if not re.fullmatch(r'v?\d+\.\d+\.\d+',tag):raise ValueError('无法识别正式版本号 '+tag)
 return tag,info
def download(tag,info,notify=lambda *args:None):
 names=['AliasPrefPort_'+tag.lstrip('v')+'.exe','AliasPrefPort.exe']
 for name in names:
  digest=next((a.get('digest') for a in (info or {}).get('assets',[]) if a['name']==name),None)
  if digest:break
 else:
  html=fetch(root+'/expanded_assets/'+tag)
  for name in names:
   anchor='/download/'+tag+'/'+name+'"'
   if anchor not in html:continue
   hit=re.search('sha256:[0-9a-f]{64}',html.split(anchor,1)[1].split('</li>',1)[0])
   if hit:digest=hit[0];break
  else:raise ValueError('未找到带 SHA-256 的正式版 EXE 附件')
 dest=Path(sys.executable)
 with tempfile.NamedTemporaryFile(dir=dest.parent,suffix='.tmp',delete=False) as f:tmp=Path(f.name)
 try:
  total=next((item['size'] for item in (info or {}).get('assets',[]) if item['name']==name),0)
  url=root+'/download/'+tag+'/'+name
  notify('正在下载 '+tag,0,total)
  with tempfile.TemporaryDirectory() as folder:
   headers=Path(folder)/'headers'
   def tick():
    nonlocal total
    size=tmp.stat().st_size
    if size and not total and headers.exists():
     lengths=re.findall(rb'(?im)^content-length: *(\d+)',headers.read_bytes())
     if lengths:total=int(lengths[-1])
    notify('正在下载 '+tag,size,total)
   request(url,'-L','-D',str(headers),'-o',str(tmp),progress=tick)
  size=tmp.stat().st_size
  notify('正在校验 SHA-256',size,size)
  data=tmp.read_bytes()
  if not data.startswith(b'MZ') or 'sha256:'+hashlib.sha256(data).hexdigest()!=digest:raise ValueError('附件校验失败')
  return tmp
 except Exception:
  tmp.unlink(missing_ok=True);raise
def install(tmp):
 code="""$ErrorActionPreference='Stop'
try {
 Wait-Process -Id $env:APP_WAIT -ErrorAction SilentlyContinue
 for($i=0;$i -lt 40;$i++){
 try{[IO.File]::Replace($env:APP_NEW,$env:APP_EXE,$env:APP_BACKUP);break}
 catch{if($i -eq 39){throw};Start-Sleep -Milliseconds 250}
 }
 $updated=Start-Process -FilePath $env:APP_EXE -PassThru
 if($updated.WaitForExit(4000) -and $updated.ExitCode -ne 0){
  [IO.File]::Replace($env:APP_BACKUP,$env:APP_EXE,$env:APP_NEW)
  Start-Process -FilePath $env:APP_EXE
  throw '新版启动失败，已恢复之前的版本。'
 }
} catch {Add-Type -AssemblyName PresentationFramework;[Windows.MessageBox]::Show($_.Exception.Message,'Alias Pref Port')}"""
 # A one-file PyInstaller restart must unpack its own resources.
 env={k:v for k,v in os.environ.items()
      if not k.startswith('_PYI_') and k not in ('TCL_LIBRARY','TK_LIBRARY','_MEIPASS2')}
 env.update(PYINSTALLER_RESET_ENVIRONMENT='1',APP_NEW=str(tmp),
            APP_BACKUP=str(tmp)+'.bak',APP_EXE=sys.executable,APP_WAIT=str(os.getpid()))
 subprocess.Popen([str(system/'WindowsPowerShell/v1.0/powershell.exe'),'-NoProfile',
                   '-NonInteractive','-Command',code],creationflags=subprocess.CREATE_NO_WINDOW,
                  cwd=Path(sys.executable).parent,env=env)
running=False
def check(win,busy,display):
 global running
 if running or busy():return
 cancelled.clear()
 running=True
 events=queue.Queue()
 state=('正在检查更新',0,0)
 phase=0
 def notify(*progress):
  events.put(progress)
 def task(fn):
  try:events.put(fn())
  except Exception as exc:events.put(exc)
 def run(fn):
  display(*state)
  threading.Thread(target=task,args=(fn,),daemon=True).start()
  win.after(90,poll)
 def poll():
  global running
  nonlocal state,phase
  phase+=1
  if cancelled.is_set():
   while not events.empty():
    item=events.get()
    if isinstance(item,tuple) and len(item)==3:continue
    if isinstance(item,Path):item.unlink(missing_ok=True)
    running=False
    display()
    return
   win.after(60,poll)
   return
  if events.empty():
   if not state[2]:display(*state,phase)
   win.after(90,poll)
   return
  result=events.get()
  if isinstance(result,tuple) and len(result)==3:
   state=result
   if not events.empty() and state[0].startswith('正在下载'):
    win.after(1,poll)
    return
   display(*state,phase)
   win.after(90,poll)
   return
  if isinstance(result,Path):
   display('校验通过，正在重启')
   def restart():
    global running
    if cancelled.is_set():
     result.unlink(missing_ok=True)
     running=False
     display()
     return
    try:install(result)
    except OSError as exc:
     running=False
     result.unlink(missing_ok=True)
     display()
     messagebox.showerror('更新失败',str(exc))
     return
    win.destroy()
   win.after(450,restart)
   return
  running=False
  display()
  if isinstance(result,Exception):
   messagebox.showerror('检查更新',str(result))
   return
  tag,info=result
  if tuple(map(int,tag.lstrip('v').split('.')))<=current:
   messagebox.showinfo('检查更新','已是最新版本  '+version)
   return
  if messagebox.askyesno('检查更新','发现正式版 '+tag+'，下载并更新？软件将自动重启。'):
   running=True
   state=('正在获取更新包',0,0)
   run(lambda:download(tag,info,notify))
 run(latest)
