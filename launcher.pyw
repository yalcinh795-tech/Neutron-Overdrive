import os,sys,json,urllib.request,hashlib,threading,queue,subprocess,tempfile,re
from pathlib import Path
from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QProgressBar,QMessageBox
from PySide6.QtCore import QTimer,Qt
from PySide6.QtGui import QIcon
ROOT=Path(os.environ['LOCALAPPDATA'])/'Neutron Overdrive'; EXE=ROOT/'NEUTRON OVERDRIVE.exe'; REPO='https://github.com/yalcinh795-tech/Neutron-Overdrive'; API='https://api.github.com/repos/yalcinh795-tech/Neutron-Overdrive/releases/latest'; q=queue.Queue()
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

class Launcher(QWidget):
 def __init__(self):
  super().__init__(); self.setWindowTitle('NEUTRON • LAUNCHER'); self.resize(520,390); self.setWindowIcon(QIcon(str(Path(__file__).with_name('Neutron.ico')))); self.setStyleSheet('QWidget{background:#0b1524;color:#e8f5ff;font-family:Segoe UI;font-size:14px} QPushButton{background:#17435a;border:1px solid #387b95;border-radius:10px;padding:14px;font-weight:600} QPushButton:hover{background:#24647e} QPushButton:disabled{color:#61788b} QProgressBar{border:0;background:#213449;border-radius:5px;text-align:center} QProgressBar::chunk{background:#50d9ee;border-radius:5px}')
  l=QVBoxLayout(self); l.setContentsMargins(36,24,36,30); l.setSpacing(12); logo=QLabel('◉  N'); logo.setStyleSheet('font-size:60px;color:#65e4fa;font-weight:700'); logo.setAlignment(Qt.AlignmentFlag.AlignCenter); l.addWidget(logo); title=QLabel('NEUTRON OVERDRIVE'); title.setStyleSheet('font-size:25px;font-weight:700'); title.setAlignment(Qt.AlignmentFlag.AlignCenter); l.addWidget(title); self.status=QLabel('Hazır'); self.status.setWordWrap(True); self.status.setAlignment(Qt.AlignmentFlag.AlignCenter); l.addWidget(self.status); self.progress=QProgressBar(); l.addWidget(self.progress); self.install=QPushButton('KUR / GÜNCELLE / ONAR'); self.install.clicked.connect(self.begin); l.addWidget(self.install); self.launch=QPushButton('UYGULAMAYI BAŞLAT'); self.launch.clicked.connect(self.start); self.launch.setEnabled(EXE.exists()); l.addWidget(self.launch); self.timer=QTimer(self); self.timer.timeout.connect(self.poll); self.timer.start(100); self.busy=False
 def begin(self):
  self.busy=True; self.status.setText('Sürüm kontrol ediliyor…'); self.install.setEnabled(False); self.launch.setEnabled(False); self.progress.setValue(0); threading.Thread(target=worker,daemon=True).start()
 def start(self):
  try:
   env=os.environ.copy(); env['PYINSTALLER_RESET_ENVIRONMENT']='1'; subprocess.Popen([str(EXE)],cwd=ROOT,env=env); self.close()
  except Exception as e: QMessageBox.critical(self,'Başlatma hatası',str(e))
 def poll(self):
  try:
   while True:
    kind,value=q.get_nowait()
    if kind=='progress': self.progress.setValue(int(value)); self.status.setText(f'İndiriliyor: %{value:.0f}')
    else:
     self.busy=False; self.status.setText(value); self.install.setEnabled(True); self.launch.setEnabled(EXE.exists())
     if kind=='error': QMessageBox.critical(self,'Kurulum hatası',value)
     else: self.progress.setValue(100)
  except queue.Empty: pass
 def closeEvent(self,e):
  if self.busy: e.ignore()
  else: e.accept()
if __name__=='__main__':
 app=QApplication(sys.argv); w=Launcher(); w.show(); sys.exit(app.exec())
