import os,sys,json,urllib.request,hashlib,threading,queue,subprocess,tempfile,re
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox
ROOT=Path(os.environ['LOCALAPPDATA'])/'Neutron Overdrive'; EXE=ROOT/'NEUTRON OVERDRIVE.exe'; REPO='https://github.com/yalcinh795-tech/Neutron-Overdrive'; API='https://api.github.com/repos/yalcinh795-tech/Neutron-Overdrive/releases/latest'; q=queue.Queue()
root=tk.Tk(); root.title('NEUTRON / LAUNCHER'); root.geometry('520x350'); root.configure(bg='#0b1524'); root.resizable(False,False)
tk.Label(root,text='N',font=('Segoe UI',58,'bold'),fg='#62dfff',bg='#0b1524').pack(); tk.Label(root,text='NEUTRON OVERDRIVE',font=('Segoe UI',22,'bold'),fg='white',bg='#0b1524').pack(); status=tk.StringVar(value='Hazır'); tk.Label(root,textvariable=status,fg='#a9c9dc',bg='#0b1524',font=('Segoe UI',11)).pack(pady=12); progress=ttk.Progressbar(root,length=440,maximum=100); progress.pack(pady=8)
def request(url): return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Neutron-Launcher','Accept':'application/vnd.github+json'}),timeout=45)
def worker():
 try:
  ROOT.mkdir(parents=True,exist_ok=True)
  with request(API) as r: data=json.load(r)
  tag=data['tag_name']; a=next(a for a in data['assets'] if a['name']=='Neutron-Overdrive.exe'); digest=a.get('digest',''); url=a['browser_download_url']; size=a['size']
  if not re.fullmatch(r'v\d+\.\d+\.\d+',tag) or url!=REPO+'/releases/download/'+tag+'/Neutron-Overdrive.exe' or not re.fullmatch(r'sha256:[0-9a-fA-F]{64}',digest): raise ValueError('Yayın doğrulanamadı')
  if EXE.exists():
   with EXE.open('rb') as f: current=hashlib.file_digest(f,'sha256').hexdigest()
   if current==digest[7:].lower(): q.put(('done','Güncel sürüm: '+tag)); return
  fd,tmp=tempfile.mkstemp(dir=ROOT,suffix='.download'); h=hashlib.sha256(); n=0
  try:
   with os.fdopen(fd,'wb') as f, request(url) as r:
    while chunk:=r.read(262144):
     n+=len(chunk); f.write(chunk); h.update(chunk); q.put(('progress',min(100,n*100/size)))
   if n!=size or h.hexdigest()!=digest[7:].lower(): raise ValueError('Dosya bütünlüğü hatası')
   if EXE.exists():
    import shutil
    shutil.copy2(EXE,ROOT/'NEUTRON OVERDRIVE.exe.bak')
   os.replace(tmp,EXE)
  finally:
   if os.path.exists(tmp): os.unlink(tmp)
  q.put(('done','Kuruldu: '+tag))
 except Exception as e: q.put(('error',str(e)))
def install():
 status.set('Sürüm kontrol ediliyor…'); update.config(state='disabled'); launch.config(state='disabled'); threading.Thread(target=worker,daemon=True).start()
def start():
 try:
  env=os.environ.copy(); env['PYINSTALLER_RESET_ENVIRONMENT']='1'; subprocess.Popen([str(EXE)],cwd=ROOT,env=env); root.destroy()
 except Exception as e: messagebox.showerror('Başlatma hatası',str(e))
def poll():
 try:
  while True:
   kind,value=q.get_nowait()
   if kind=='progress': progress['value']=value; status.set(f'İndiriliyor: %{value:.0f}')
   else:
    status.set(value); update.config(state='normal'); launch.config(state='normal' if EXE.exists() else 'disabled')
    if kind=='error': messagebox.showerror('Kurulum hatası',value)
    else: progress['value']=100
 except queue.Empty: pass
 root.after(100,poll)
update=tk.Button(root,text='KUR / GÜNCELLE / ONAR',command=install,bg='#17617c',fg='white',font=('Segoe UI',12,'bold'),relief='flat'); update.pack(fill='x',padx=40,pady=5)
launch=tk.Button(root,text='UYGULAMAYI BAŞLAT',command=start,bg='#214b40',fg='white',font=('Segoe UI',12,'bold'),relief='flat',state='normal' if EXE.exists() else 'disabled'); launch.pack(fill='x',padx=40,pady=5)
root.after(100,poll); root.mainloop()
