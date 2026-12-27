import os,re,json,copy,sys,collections,struct
from pathlib import Path
from read_aps import entries,unpack
assets=Path(__file__).parent/'assets'
A=(assets/'base.json').read_bytes()
s=(assets/'base.aps').read_bytes()
hs='AutoStudio_AliasHotkeys.scm';ss='AutoStudio_shelves.scm'
def readpair(raw):
 files=dict(entries(raw))
 return tuple(unpack(files[k]).decode('latin1').replace('\r\n','\n') for k in (hs,ss))
sc,sh=readpair(s)
class P(list):pass
def emit(x,n=0):
 if isinstance(x,P):
  tab='\t'*(n+1)
  return '{'+('' if not x else '\r\n'+tab+(',\r\n'+tab).join(json.dumps(k,ensure_ascii=False)+': '+emit(v,n+1) for k,v in x)+'\r\n'+'\t'*n)+'}'
 if type(x)==dict:return emit(P(x.items()),n)
 return json.dumps(x,ensure_ascii=False,allow_nan=False)
def conv(x,puck=False):
 r={k:v for k,v in x.items() if k not in ['__children__','__name__']}
 if not puck:
  if 'functionName' in r:
   r['isChecked']=bool(r.get('checkState')) if r.get('isCheckable') else True
   for k in ['checkState','tristate','secondaryActionType','isWhatsNew']:r.pop(k,None)
  else:
   for k in ['isActive','activeActionIndex']:r.pop(k,None)
 return P(list(r.items())+[(z['__name__'],conv(z,puck)) for z in x.get('__children__',[])])
def get(p,k):return next(v for i,v in p if i==k)
def put(p,k,v):
 for n,(i,j) in enumerate(p):
  if i==k:p[n]=(k,v);return
 p.append((k,v))

def flat(a):
 if not isinstance(a,dict):return a
 r={k:v for k,v in a.items() if k not in ('__children__','__name__')}
 for i in a.get('__children__',[]):
  k=i['__name__']
  if k in r:continue
  r[k]=flat(i)
 return r

def child(x,k):return next(z for z in x['__children__'] if z['__name__']==k)
def tree(p,name='root'):
 if not isinstance(p,P):return p
 node={'__name__':name}
 for k,v in p:
  if isinstance(v,P):node.setdefault('__children__',[]).append(tree(v,k))
  else:node[k]=v
 return node
def fromjson(raw):
 j=json.loads(raw)
 if j.get('__type__')!='alias.prefs':raise ValueError('请选择 Alias 导出的完整偏好 JSON')
 return j if '__children__' in j else tree(json.loads(raw,object_pairs_hook=P))
def lower(new):
 bb=child(new,'BaseWorkspace');t=flat(bb)
 g=t['Shortcuts']['Global']
 b=json.loads(A)['BaseWorkspace']
 a=t['Layouts'].get('al_mmshelf')
 doc=json.loads(A,object_pairs_hook=P);base=get(doc,'BaseWorkspace');lay=get(base,'Layouts')
 src=flat(new)['Workspaces'];ws=get(doc,'Workspaces')
 put(ws,'active_workspace',src['active_workspace'])
 put(base,'Shortcuts',t['Shortcuts'])
 
 for k in src:
  if k=='active_workspace':continue
  if k not in dict(ws):put(ws,k,P([('Name',k)]))
  w=get(ws,k);put(w,'Config',src[k]['Config'])
  if 'States' in src[k]:put(w,'States',{i:v for i,v in src[k]['States'].items() if i not in ['preferenceControl','PluginMgrEditor']})
  if 'Settings' in src[k]:
   settings=copy.deepcopy(src[k]['Settings'])
   for i in ['preferenceControl','PluginMgrEditor','CustomPuck']:settings.pop(i,None)
   put(w,'Settings',settings)
 pk='al_custom_puck_data'
 for key in ['Shelves','MarkingMenus']:put(base,key,t.get(key,b[key]))
 names=[]
 for x in child(bb,'Layouts')['__children__']:
  k=x['__name__']
  if k=='al_mmshelf':
   z=conv(x);put(z,'title',b['Layouts'][k]['title'])
   def strip(y):
    if isinstance(y,P):
     if 'functionName' in dict(y):y[:]=[(k,v) for k,v in y if k not in ('customIcon','isChecked')]+[('isChecked',get(y,'isChecked'))]
     for k,v in y:strip(v)
   strip(z);put(lay,k,z);continue
  if k in t.get('Shelves',{}) or k in t.get('MarkingMenus',{}) or k=='al_steppershelf':
   names.append(k);put(lay,k,conv(x,k==pk))
 for group in ['AliasPrefsSymbols','GlobalSymbols']:
  for k,v in t['Data'].get(group,{}).items():
   if k.startswith('conf_custom_puck_') or 'shelf' in k.lower():put(get(get(base,'Data'),group),k,v)
 
 return finish(doc),f'{len(g)} 个快捷键 · {len(src)-1} 个工作空间'
def finish(doc):
 buf=(emit(doc)+'\r\n').encode()
 j=json.loads(buf)
 assert j['__ver__']==115 and j['BaseWorkspace']['Shortcuts']['Global']
 return buf
def pack(changes):
 end=int(s[61:84]);data=bytearray(s[:85]);tail=bytearray(s[end:])
 p=tail.index(b'package.entry\n@\n')+len(b'package.entry\n@\n')
 original=dict(entries(s))
 while tail[p:p+4]==b'\x02\0\0\0':
  a=p+12;e=tail.index(0,a);k=tail[a:e].decode()
  if k=='.':struct.pack_into('<Q',tail,e+1,len(data));break
  v=changes.get(k,original[k])
  struct.pack_into('<QQ',tail,e+1,len(data),len(v))
  if k in changes:tail[e+25]=0
  data.extend(v);p=e+26
 data[61:84]=str(len(data)).ljust(23).encode()
 return bytes(data+tail)

mapping={'MultiLister':'MlistShaders','ToolLocator':'CommandSearch','Workspaces/Active_modeling':'modeling_activate','Workspaces/Active_subds':'subds_activate','Workspaces/Active_Visualize#1':'render_activate'}
skip={'CustomPuckOpen','Workspaces/Active_Markup#1','IncreaseManipulatorScale','DecreaseManipulatorScale','GrowSelection','ShrinkSelection','DisplayActiveCurrent'}

def parse(t):
 return [(k,'+'.join(re.findall(r"'(\w+)",m)+[v]).replace('Control','Ctrl')) for k,m,v in re.findall(r'\(ui-hotkey "([^"]+)"(.*?) "([^"]+)"\)',t)]

main=parse(sc.split(';; Context = alias_window')[1])
def toaps(new):
 bb=child(new,'BaseWorkspace')
 keys=child(child(bb,'Shortcuts'),'Global')['__children__']
 ws=child(new,'Workspaces')
 ref=flat(ws).get(ws.get('active_workspace'),{}).get('Config',{}).get('MarkingMenu','al_mmshelf')
 mm=child(child(bb,'Layouts'),ref)
 q=json.dumps
 lines=[];report=[]
 for i in keys:
  k=i['function'];v=i['sequence'];name=mapping.get(k,k)
  if (k in skip and (k!='DisplayActiveCurrent' or any(z['function']=='DiagnosticShade_MultiColor' for z in keys))) or not v or 'Num+' in v or v.endswith('+'):report.append([v,k,'','omitted']);continue
  *mods,key=v.split('+')
  key={'PgDown':'PageDN','PgUp':'PageUP'}.get(key,key)
  if 'Shift' in mods and key in list('1234567890'):
   mods.remove('Shift');key=')!@#$%^&*('[int(key)]
  mods=''.join(" '"+('Control' if m=='Ctrl' else m) for m in mods)
  if not re.fullmatch(r'[\w./ #_-]+',name) or any(x not in ['Shift','Ctrl','Alt'] for x in v.split('+')[:-1]):raise ValueError(v)
  lines.append(f'(ui-hotkey {q(name)}{mods} {q(key)})')
  report.append([v,k,name,'mapped' if k in mapping else 'original' if k in dict(main) else 'unverified'])
 ids=[i['function'] for i in keys]
 if 'DiagnosticShade_MultiColor' in ids and 'DisplayActiveCurrent' in ids:
  line=next(l for l in lines if '"DiagnosticShade_MultiColor"' in l)
  lines.remove(line);lines.insert(sum(x[-1]!='omitted' for x in report[:ids.index('DisplayActiveCurrent')]),line)
 def cr(s):return s.replace('\n','\r\n').encode('mbcs')
 hk=cr(sc[:sc.index('(ui-hotkey',sc.index(';; Context = alias_window'))]+'\n'.join(lines)+'\n'+sc[sc.index(';; WorkFlow index 1',sc.index(';; Context = alias_window')):])
 def q(v):return json.dumps(v,ensure_ascii=False)
 def shelf(flat):
  text=sh[:sh.index('(ui-menu "Selection"')]
  used=set(re.findall(r'\(ui-shelf-entry "([^"]+)"',text))
  def tool(i):
   nonlocal text
   name=i['functionName'];base=i.get('instanceOf',name.split('#')[0])
   if name in used:name=base+'#'+str(5000+len(used))
   used.add(name)
   text+=f'(ui-shelf-entry "{name}" "{base}" \n'
   for group in i.get('__children__',[]):
    assert group['__name__']=='symbols'
    for k,v in group.items():
     if k=='__name__':continue
     if isinstance(v,list):
      if v[0]=='bounded':v=v[-1]
      else:continue
     if isinstance(v,bool):v=int(v)
     if isinstance(v,(float,int,str)):text+=f'\t(ui-new-symbol "{k}" {q(v)})\n'
   text+="\t( list 'usertitle "+q(i['title'])+" )\n\t( list 'userlabel "+q(i.get('attributeString',i['title']))+" )\n )\n"
   return name
  for side,label in zip(('MmLeft','MmMiddle','MmRight'),('Selection','Translation','Display')):
   m=child(mm,mm[side])
   start=sh.index('(ui-menu "Selection"' if label=='Selection' else '(ui-symbol "'+label+'"')
   text+=sh[start:sh.index('(ui-shelf-entry',start)]
   for i in m.get('__children__',[]):
    if i.get('isSubMenu'):
     sub=i['__children__'];idx=i.get('activeActionIndex',0)
     if flat:
      name=tool(sub[idx]);print(i['title'],name)
     else:
      name=i['title']
      if name in used or '"'+name+'"' in text:name=i['__name__']
      if name in used or '"'+name+'"' in text:name='Group'+str(len(used))
      used.add(name)
      text+=f'(ui-submenu "{name}" )\n'
      if name!=i['title']:text+=f'(ui-choice-label "{name}" {q(i["title"])} )\n'
      for n,it in enumerate(sub):
       sn=tool(it);active=' ( list "active" #t )' if n==idx else ''
       text+=f'(ui-submenu-add-entry "{name}" "{sn}"{active} )\n'
    else:name=tool(i)
    text+=f'(ui-shelf-add-entry "{label}" "{name}" )\n\n'
  text+=sh[sh.index('(ui-level-state "al_mmshelf"'):]
  return cr(text)
 
 changes={hs:hk,ss:shelf(False)}
 buf=pack(changes)
 files=dict(entries(buf))
 assert len(files)==43 and all(unpack(files[k])==v for k,v in changes.items())
 legacy=unpack(dict(entries(s))['AutoStudio_default3D_ShortMenu.scm']).decode('latin1')
 omitted=[]
 for seq,cmd,mapped,state in report:
  if state=='omitted':
   omitted.append((seq,cmd,'skip'))
  elif state=='unverified' and '"'+cmd+'"' not in legacy:
   omitted.append((seq,cmd,'check'))
 count=sum(row[2]=='skip' for row in omitted)
 return buf,f'{len(lines)} 个快捷键 · 跳过 {count} 项',omitted

def reverse(raw):
 if not raw.startswith(b'\x8fAutodeskPortablePackageFile'):raise ValueError('无法识别 APS 文件头')
 hot,sh=readpair(raw)
 doc=json.loads(A,object_pairs_hook=P);base=get(doc,'BaseWorkspace');lay=get(base,'Layouts')
 rev={v:k for k,v in mapping.items()}
 g={};excluded=[]
 bindings=parse(hot.split(';; Context = alias_window')[1].split(';; WorkFlow index 1')[0])
 for old,v in bindings:
  if old in ('paint_activate','default3D_activate') and any(k=='modeling_activate' for k,_ in bindings):
   if old=='paint_activate':excluded.append((v,old,'old'))
  name=rev.get(old,old)
  if old=='default3D_activate':name='Workspaces/Active_default3D'
  parts=v.split('+');key=parts.pop()
  if key in list(')!@#$%^&*('):
   if 'Shift' not in parts:parts.append('Shift')
   key=str(')!@#$%^&*('.index(key))
  key={'PageDN':'PgDown','PageUP':'PgUp'}.get(key,key)
  ident={'Workspaces/Active_Visualize#1':'Active_Visualize','Workspaces/Active_default3D':'Active_default3D'}.get(name,name)
  g[ident]={'function':name,'sequence':'+'.join(parts+[key])}
 if not g:raise ValueError('未找到 AutoStudio 主窗口快捷键')
 put(base,'Shortcuts',{'Global':g})
 templates={}
 def scan(a):
  if isinstance(a,dict):
   if a.get('instanceOf'):templates[a['instanceOf']]=a
   for v in a.values():scan(v)
 scan(json.loads(A)['BaseWorkspace']['Layouts'])
 tools={};groups={};labels={};menus={};roots={}
 for block in re.split(r'(?m)(?=^\(ui-)',sh):
  args=re.findall(r'"([^"\n]*)"',block.split('\n')[0])
  if not args:continue
  k=args[0]
  if block.startswith('(ui-shelf-entry '):
   cmd=args[1];z=copy.deepcopy(templates.get(cmd,{}))
   z.update(__type__='layout.menuitem',functionName=k,instanceOf=cmd,isActive=True,isVisible=True,isChecked=True,isCheckable=False,isHighlighted=False,inShortMenu=True,sequence='',toolTip='')
   if 'optionAction' in z:z['optionAction']=k+'/option'
   for field,attr in [('usertitle','title'),('userlabel','attributeString')]:
    match=re.search("'"+field+r'\s+"([^"]*)"',block);z[attr]=match[1] if match else cmd
   syms={}
   for n,v in re.findall(r'\(ui-new-symbol "([^"]+)"\s+("[^"]*"|[-+0-9.eE]+)\)',block):
    try:syms[n]=json.loads(v)
    except ValueError:pass
   z.pop('symbols',None)
   if syms:z['symbols']=syms
   tools[k]=z
  elif block.startswith('(ui-submenu '):groups[k]=[]
  elif block.startswith('(ui-submenu-add-entry '):groups.setdefault(k,[]).append(args[1])
  elif block.startswith('(ui-choice-label '):labels[k]=args[1]
  elif block.startswith('(ui-level-add-menu '):roots.setdefault(k,[]).append(args[1])
  elif block.startswith('(ui-shelf-add-entry '):menus.setdefault(k,[]).append(args[1])
 def item(k,seen=()):
  if k in groups and k not in seen and len(seen)<8:
   return P([('title',labels.get(k,k)),('isSubMenu',True),('isVisible',True),('isHighlighted',False)]+[(z,item(z,seen+(k,))) for z in groups[k]])
  if k not in tools:excluded.append(("—",k,"tool"))
  return tools.get(k,dict(__type__='layout.menuitem',functionName=k,title=k,isVisible=True,isActive=True))
 for root in ['al_mmshelf','classicPanelShelves','al_toolshelf']:
  if root not in roots:continue
  orig=get(lay,root)
  out=P([(k,v) for k,v in orig if not isinstance(v,P)])
  if root=='al_mmshelf':
   for side,label in zip(['MmLeft','MmMiddle','MmRight'],roots[root]):put(out,side,label)
  for name in roots[root]:
   out.append((name,P([('__type__','layout.menu'),('title',name)]+[(k,item(k)) for k in menus.get(name,[])])))
  put(lay,root,out)
 return finish(doc),f'{len(g)} 个快捷键 · {len(groups)} 个集合定义',excluded
def convert(mode,src):
 raw=Path(src).read_bytes()
 if mode==2:return reverse(raw)
 j=fromjson(raw)
 if mode==1:return toaps(j)
 return (*lower(j),[])
def export(mode,src):
 src=Path(src)
 if mode not in (0,1,2) or src.suffix.lower()!=('.aps' if mode==2 else '.json'):
  raise ValueError('所选文件格式与转换方式不匹配')
 ext='.aps' if mode==1 else '.json'
 result=None
 for i in range(100):
  path=src.with_name(src.stem+'_rebuild'+(f'{i:02d}' if i else '')+ext)
  if path.exists():continue
  if result is None:result=convert(mode,src)
  buf,stat,skip=result
  try:f=path.open('xb')
  except FileExistsError:continue
  try:
   with f:f.write(buf)
  except Exception:
   path.unlink(missing_ok=True)
   raise
  return path,stat,skip
 raise ValueError('已达到 _rebuild99 上限，请先清理原目录中的转换文件。')
