import sys, math, time
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QRadialGradient, QLinearGradient, QFont, QIcon
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFrame,QComboBox,QTableWidget,QTableWidgetItem,QHeaderView,QStackedWidget,QAbstractItemView
import engine

STYLE='''QWidget {background:#0b1220;color:#e8f1fc;font-family:Segoe UI;font-size:13px;} QFrame#panel {background:#111d2e;border:1px solid #24374c;border-radius:14px;} QLabel {background:transparent;} QPushButton {background:#17283c;border:1px solid #2a4057;border-radius:9px;padding:10px 14px;text-align:left;} QPushButton:hover {background:#22445c;border-color:#4ad9ee;} QPushButton:checked {background:#17435a;border-color:#45c8df;} QPushButton:disabled {color:#60758b;} QComboBox {background:#14243a;border:1px solid #35516b;border-radius:8px;padding:8px;} QTableWidget {background:#111d2e;alternate-background-color:#142338;border:0;gridline-color:#26394d;selection-background-color:#23556b;} QHeaderView::section {background:#192c41;color:#9eb8ce;padding:9px;border:0;}'''
class Reactor(QWidget):
    def __init__(self,radar):
        super().__init__(); self.radar=radar; self.setMinimumHeight(245); self.setCursor(Qt.CursorShape.PointingHandCursor); self.t=QTimer(self); self.t.timeout.connect(self.update); self.t.start(16)
    def mousePressEvent(self,e):
        if math.hypot(e.position().x()-self.width()/2,e.position().y()-self.height()/2)<min(self.width(),self.height())*.32: self.radar.toggle()
    def paintEvent(self,e):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.translate(self.width()/2,self.height()/2); s=min(self.width(),self.height())/340; p.scale(s,s)
        active=bool(self.radar.worker and self.radar.worker.is_alive() and not self.radar.stop.is_set()); color=QColor('#62efb5' if active else '#54dfff'); t=time.monotonic()
        g=QRadialGradient(0,0,164); g.setColorAt(0,QColor('#17435a')); g.setColorAt(.65,QColor('#102638')); g.setColorAt(1,QColor('#0b1220')); p.setPen(Qt.PenStyle.NoPen); p.setBrush(g); p.drawEllipse(QPointF(0,0),164,164)
        for r in (147,136,119,101):
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor('#27465c'),1)); p.drawEllipse(QPointF(0,0),r,r)
        for i in range(72):
            a=i*math.pi/36; r=142 if i%6==0 else 146; p.setPen(QPen(QColor('#6b9cb0' if i%6==0 else '#35596c'),1.4)); p.drawLine(QPointF(r*math.cos(a),r*math.sin(a)),QPointF(152*math.cos(a),152*math.sin(a)))
        for r,angle,span in [(136,t*42,100),(119,-t*28,65),(101,t*55,36)]:
            for w,alpha in [(13,14),(8,30),(4,90),(2,255)]:
                c=QColor(color); c.setAlpha(alpha); pen=QPen(c,w); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen); p.drawArc(QRectF(-r,-r,r*2,r*2),int(angle%360*16),span*16)
        g=QRadialGradient(-25,-35,145); g.setColorAt(0,QColor('#355b70')); g.setColorAt(.55,QColor('#132c40')); g.setColorAt(1,QColor('#08121e')); p.setBrush(g); p.setPen(QPen(color,2)); p.drawEllipse(QPointF(0,0),83,83)
        p.setBrush(Qt.BrushStyle.NoBrush); pen=QPen(color,6); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen); p.drawArc(QRectF(-25,-25,50,50),125*16,290*16); p.drawLine(QPointF(0,-35),QPointF(0,-5)); p.setFont(QFont('Segoe UI',10,QFont.Weight.DemiBold)); p.drawText(QRectF(-80,40,160,24),Qt.AlignmentFlag.AlignCenter,'DURDUR' if active else 'BAŞLAT')
class TacticalHUD(QWidget):
    def __init__(self,r):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.r=r; self.data=[]; self.stamp=time.time(); self.resize(340,410); self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating); self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.drag=None
        screen=QApplication.primaryScreen().availableGeometry(); self.move(screen.right()-350,screen.top()+95)
        self.timer=QTimer(self); self.timer.timeout.connect(self.update); self.timer.start(100)
    def feed(self,data,now): self.data=list(data); self.stamp=now
    def mousePressEvent(self,e): self.drag=e.globalPosition().toPoint()-self.pos()
    def mouseMoveEvent(self,e):
        if self.drag is not None: self.move(e.globalPosition().toPoint()-self.drag)
    def mouseReleaseEvent(self,e): self.drag=None
    def paintEvent(self,e):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(QPen(QColor('#34596e'),1)); p.setBrush(QColor(10,20,32,245)); p.drawRoundedRect(QRectF(1,1,338,408),16,16)
        def txt(x,y,w,h,t,c,size=10,bold=False,align=Qt.AlignmentFlag.AlignLeft):
            p.setPen(QColor(c)); p.setFont(QFont('Segoe UI',size,QFont.Weight.DemiBold if bold else QFont.Weight.Normal)); p.drawText(QRectF(x,y,w,h),align|Qt.AlignmentFlag.AlignVCenter,t)
        txt(16,10,300,24,'NEUTRON  /  TAKTİK','#70e4fa',13,True); txt(16,34,300,18,self.r.zone.get()+'  •  TAHMİNİ TAKİP','#8fa8bc',9)
        for i in range(5):
            y=61+i*64; p.setPen(QPen(QColor('#263c50'),1)); p.setBrush(QColor('#142235')); p.drawRoundedRect(QRectF(12,y,316,58),9,9)
            if i>=len(self.data): txt(24,y,280,58,'Veri bekleniyor','#73899d'); continue
            rem,k,x,yy,duration,name=self.data[i]; rem-=max(0,time.time()-self.stamp); sec=max(0,math.ceil(rem)); col='#ff657a' if 0<rem<=10 else '#ffc36b' if 0<rem<=60 else '#6ce4b6' if rem>0 else '#8298ad'
            if 0<rem<=10 and int(time.time()*2)%2: p.setPen(QPen(QColor(col),1.5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(QRectF(12,y,316,58),9,9)
            txt(23,y+4,190,20,f'#{k:02} '+name.replace('Karus ','').replace(' Knight',''),'#e0edf8',9,True); txt(23,y+25,170,18,f'X {x}  /  Y {yy}','#91a9bd',9)
            txt(210,y+4,106,38,f'{sec//60:02}:{sec%60:02}',col,21,True,Qt.AlignmentFlag.AlignRight)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#293c50')); p.drawRoundedRect(QRectF(23,y+48,293,4),2,2); p.setBrush(QColor(col)); p.drawRoundedRect(QRectF(23,y+48,293*min(1,max(0,rem/duration)),4),2,2)
        txt(16,383,310,18,'F9 Gizle  •  F10 '+('Sessiz' if self.r.muted else 'Ses açık'),'#8fa8bc',9)
class Window(QMainWindow):
    def __init__(self,r,root):
        super().__init__(); self.r=r; self.root=root; self.hud=TacticalHUD(r); r.draw_hud=self.hud.feed; r.hud.withdraw(); self.hud.show(); self.setWindowTitle('NEUTRON • REBORN 28'); self.resize(1080,650); self.setMinimumSize(850,540); self.setWindowIcon(QIcon(str(Path(__file__).with_name('Neutron.ico')))); self.setStyleSheet(STYLE)
        base=QWidget(); self.setCentralWidget(base); outer=QHBoxLayout(base); outer.setContentsMargins(16,16,16,16); outer.setSpacing(18)
        side=QFrame(); side.setObjectName('panel'); side.setFixedWidth(190); sl=QVBoxLayout(side); sl.setContentsMargins(12,20,12,16); outer.addWidget(side); logo=QLabel('◉  NEUTRON'); logo.setStyleSheet('font-size:21px;font-weight:700;color:#59e0f6'); sl.addWidget(logo); sl.addWidget(QLabel('OVERDRIVE / REBORN')); sl.addSpacing(25)
        self.stack=QStackedWidget(); outer.addWidget(self.stack,1); self.nav=[]
        for i,title in enumerate(['Radar merkezi','Bölgeler','Sistem ayarları']):
            b=QPushButton(title); b.setCheckable(True); b.clicked.connect(lambda checked=False,i=i:self.page(i)); sl.addWidget(b); self.nav.append(b)
        for title,fn in [('Öğrenme merkezi',r.learning_center),('Analiz merkezi',r.analytics),('Güncellemeler',r.update_center),('HUD göster / gizle',r.toggle_hud),('Verileri aktar',r.export)]:
            b=QPushButton(title); b.clicked.connect(lambda checked=False,fn=fn:fn()); sl.addWidget(b)
        sl.addStretch(); sl.addWidget(QLabel('CARNAC  /  USKO')); sl.addWidget(QLabel('v28.0.0 • Yerel motor'))
        home=QWidget(); hl=QVBoxLayout(home); self.stack.addWidget(home); title=QLabel('Radar kontrol merkezi'); title.setStyleSheet('font-size:30px;font-weight:700'); hl.addWidget(title); self.status=QLabel('Sistem hazır'); self.status.setStyleSheet('color:#62dfbd;font-size:15px'); hl.addWidget(self.status); hl.addWidget(Reactor(r),1)
        metrics=QHBoxLayout(); self.metrics=[]
        for title in ['KAYITLI NOKTA','OCR TARAMASI','AKTİF SAYAÇ']:
            f=QFrame(); f.setObjectName('panel'); l=QVBoxLayout(f); l.addWidget(QLabel(title)); val=QLabel('0'); val.setStyleSheet('font-size:29px;font-weight:700;color:#6de4f6'); l.addWidget(val); self.metrics.append(val); metrics.addWidget(f)
        hl.addLayout(metrics); self.notice=QLabel('F8 Tarama  •  F9 HUD  •  F10 Ses'); hl.addWidget(self.notice)
        reg=QWidget(); rl=QVBoxLayout(reg); self.stack.addWidget(reg); rl.addWidget(QLabel('Bölge kayıtları / tahmini süreler')); self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels(['Yaratık','Konum','Ölçüm','Süre','Kalan']); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setAlternatingRowColors(True); rl.addWidget(self.table); self.table.itemSelectionChanged.connect(self.select)
        for group in [[('Bölge ekle',r.add_point),('Kesildi',r.manual_death),('Yeniden görüldü',r.manual_spawn)],[('Süre ayarla',r.set_duration),('İptal',r.cancel_timer),('Adayı onayla',r.confirm_candidate)]]:
            line=QHBoxLayout(); rl.addLayout(line)
            for title,fn in group:
                b=QPushButton(title); b.clicked.connect(lambda checked=False,fn=fn:fn()); line.addWidget(b)
        settings=QWidget(); st=QVBoxLayout(settings); self.stack.addWidget(settings); st.addWidget(QLabel('Takip bölgesi')); self.zone=QComboBox(); self.zone.addItems(['GG SLOT','BOWL']); self.zone.setCurrentText(r.zone.get()); self.zone.currentTextChanged.connect(r.zone.set); st.addWidget(self.zone)
        for title,fn in [('Veritabanı yedekle',r.backup_db),('Sesi aç / kapat',r.mute),('Türkçe ses testi',lambda:r.enqueue_voice('Neutron sistemi hazır.',time.time()+10))]:
            b=QPushButton(title); b.clicked.connect(lambda checked=False,fn=fn:fn()); st.addWidget(b)
        st.addStretch(); self.page(0); self.tick=QTimer(self); self.tick.timeout.connect(self.pump); self.tick.start(30); self.last=0; self.ids=[]
    def page(self,i):
        self.stack.setCurrentIndex(i)
        for j,b in enumerate(self.nav): b.setChecked(i==j)
    def select(self):
        row=self.table.currentRow()
        if 0<=row<len(self.ids): self.r.tree.selection_set(self.ids[row])
    def pump(self):
        try: self.root.update()
        except engine.tk.TclError: QApplication.instance().quit(); return
        self.r.hud.withdraw(); self.hud.setVisible(self.r.hud_visible)
        if time.monotonic()-self.last<.5:return
        self.last=time.monotonic(); r=self.r; self.status.setText(r.status.get()); self.notice.setText(r.update_notice.get() or 'F8 Tarama  •  F9 HUD  •  F10 Ses'); self.zone.setEnabled(not (r.worker and r.worker.is_alive())); ids=list(r.tree.get_children()); selected=r.tree.selection(); self.table.blockSignals(True); self.ids=ids; self.table.setRowCount(len(ids))
        for i,k in enumerate(ids):
            for j,v in enumerate(r.tree.item(k,'values')): self.table.setItem(i,j,QTableWidgetItem(str(v)))
            if k in selected:self.table.selectRow(i)
        self.table.blockSignals(False); z=r.zone.get(); count=r.db.execute('SELECT count(*) FROM scans WHERE zone=?',(z,)).fetchone()[0]; active=r.db.execute('SELECT count(*) FROM timers JOIN points ON points.id=timers.point WHERE zone=? AND death+duration>?',(z,time.time())).fetchone()[0]
        for label,v in zip(self.metrics,[len(ids),count,active]):label.setText(str(v))
    def closeEvent(self,e):
        self.tick.stop(); self.hud.close(); self.r.close(); e.accept()
if __name__=='__main__':
    app=QApplication(sys.argv); root=engine.tk.Tk(); root.withdraw(); r=engine.Radar(root); root.withdraw(); root.after_cancel(r.animation_job); r.animation_job=root.after(86400000,lambda:None); w=Window(r,root); w.show(); sys.exit(app.exec())
