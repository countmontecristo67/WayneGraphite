// WayneGraphite • space preview for Dolphin 25.04, Qt 6.
#include <QApplication>
#include <QGenericPlugin>
#include <QDialog>
#include <QLabel>
#include <QFile>
#include <QDir>
#include <QDirIterator>
#include <QMimeDatabase>
#include <QVBoxLayout>
#include <QPlainTextEdit>
#include <QImageReader>
#include <QKeyEvent>
#include <QPointer>
#include <QProcess>
#include <QScreen>
#include <QSettings>
#include <QRegularExpression>
#include <QTimer>
#include <KFileItem>

// Dolphin exports these methods from libdolphinprivate.so.6.
// Look up the actual widget via its Qt metaobject, restricted to Dolphin.
class DolphinView : public QWidget {
public:
    KFileItemList selectedItems() const;
};
class Peek : public QObject {
    QPointer<QDialog> dialog;
    void showFile(const QString &path,QWidget *owner){
        QFileInfo f(path);
        if(!f.isDir()&&!f.isFile())return;
        auto d=new QDialog(owner,Qt::Dialog|Qt::FramelessWindowHint);
        dialog=d;
        d->setAttribute(Qt::WA_DeleteOnClose);
        d->setWindowTitle("WayneGraphite Peek");
        d->setObjectName("WaynePeek");
        d->resize(qMin(owner->screen()->availableGeometry().width()-60,860),
                  qMin(owner->screen()->availableGeometry().height()-60,600));
        d->setStyleSheet("#WaynePeek {background:#151b20;border:1px solid #495961;border-radius:16px;}"
          "#WaynePeek QLabel {color:#dae6ed;font-size:14px;} #WaynePeek QPlainTextEdit {background:#101518;color:#e3eaee;border:0;padding:16px;font:14px monospace;}");
        auto col=new QVBoxLayout(d);
        col->setContentsMargins(22,18,22,18);
        auto title=new QLabel;title->setTextFormat(Qt::PlainText);
        title->setText(title->fontMetrics().elidedText(f.fileName(),Qt::ElideMiddle,d->width()-65));
        title->setStyleSheet("font-weight:600;");col->addWidget(title);
        auto canvas=new QLabel;canvas->setAlignment(Qt::AlignCenter);canvas->setTextFormat(Qt::PlainText);
        col->addWidget(canvas,1);
        auto text=[&](const QString &s){
            canvas->hide();auto view=new QPlainTextEdit;view->setReadOnly(true);
            view->setPlainText(s);col->addWidget(view,1);
        };
        auto mime=QMimeDatabase().mimeTypeForFile(f,QMimeDatabase::MatchExtension);
        QSize size(d->width()-48,d->height()-108);
        QString info=mime.name();
        if(f.isDir()){
            QStringList result;QDirIterator it(path,QDir::AllEntries|QDir::NoDotAndDotDot);
            while(it.hasNext() && result.size()<250){it.next();result<<(it.fileInfo().isDir()?"▸  ":"    ")+it.fileName();}
            result.sort(Qt::CaseInsensitive);if(it.hasNext())result<<"…";
            text(result.isEmpty()?tr("Пустая папка"):result.join("\n"));
        }else if(mime.name()=="application/pdf"){
            canvas->setText(tr("Открываю первую страницу…"));
            auto job=new QProcess(d);
            connect(job,&QProcess::errorOccurred,canvas,[canvas](){canvas->setText("Для PDF нужен pdftoppm");});
            connect(job,&QProcess::finished,canvas,[canvas,job,size](){
                QPixmap pix;
                if(pix.loadFromData(job->readAllStandardOutput(),"PNG"))canvas->setPixmap(pix.scaled(size,Qt::KeepAspectRatio,Qt::SmoothTransformation));
                else canvas->setText("Страница недоступна");
            });
            QTimer::singleShot(6500,job,[job](){if(job->state()!=QProcess::NotRunning)job->kill();});
            job->start("/usr/bin/pdftoppm",{"-f","1","-singlefile","-scale-to","1100","-png",path});
            info="PDF  ·  1";
        }else if(mime.name().startsWith("image/") && f.size()<=64000000){
            QImageReader reader(path);reader.setAutoTransform(true);
            QSize original=reader.size();
            if(original.isValid() && qint64(original.width())*original.height()<=90000000){
                if(original.width()>size.width()||original.height()>size.height())reader.setScaledSize(original.scaled(size,Qt::KeepAspectRatio));
                auto image=reader.read();
                if(!image.isNull()){
                    canvas->setPixmap(QPixmap::fromImage(image));
                    info=QString("%1 × %2").arg(original.width()).arg(original.height());
                }else canvas->setText("Изображение недоступно");
            }else canvas->setText("Изображение слишком большое или не поддерживается");
        }else{
            QFile file(path);
            if(file.open(QIODevice::ReadOnly)){
                auto data=file.read(128*1024);
                if(!data.contains('\0') && data.isValidUtf8()){
                    if(!file.atEnd())data+="\n…";
                    text(QString::fromUtf8(data));
                }else canvas->setText(mime.comment()+"\n\n"+f.lastModified().toString("dd.MM.yyyy   hh:mm"));
            }else canvas->setText("Нет доступа к файлу");
        }
        col->addWidget(new QLabel(QLocale().formattedDataSize(f.size())+"     ·     "+info+"                       Space / Esc    Закрыть"));
        d->show();d->raise();d->activateWindow();
    }
public:
    using QObject::QObject;
    bool eventFilter(QObject *obj,QEvent *ev) override{
        if(ev->type()!=QEvent::KeyPress && ev->type()!=QEvent::ShortcutOverride)return false;
        auto key=static_cast<QKeyEvent*>(ev);
        if(key->modifiers()!=Qt::NoModifier)return false;
        if(dialog && (key->key()==Qt::Key_Space||key->key()==Qt::Key_Escape)){
            ev->accept();
            if(ev->type()==QEvent::KeyPress && !key->isAutoRepeat())dialog->close();
            return true;
        }
        if(key->key()!=Qt::Key_Space || QApplication::activePopupWidget())return false;
        auto w=QApplication::focusWidget();
        if(!w||w!=obj||!w->inherits("KItemListContainer"))return false;
        QWidget *view=w;
        while(view&&!view->inherits("DolphinView")){
            if(view->inherits("QLineEdit")||view->inherits("QTextEdit")||view->inherits("QPlainTextEdit")||view->inherits("QAbstractButton"))return false;
            view=view->parentWidget();
        }
        if(!view || view->findChild<QWidget*>("WaynePeek"))return false;
        for(auto editor:view->findChildren<QWidget*>())
            if(editor->isVisible() && (editor->inherits("QLineEdit")||editor->inherits("QTextEdit")||editor->inherits("QPlainTextEdit")))return false;
        QSettings prefs(QDir::homePath()+"/.config/WayneGraphite/peek.ini",QSettings::IniFormat);
        if(!prefs.value("enabled",true).toBool())return false;
        auto list=static_cast<DolphinView*>(view)->selectedItems();
        if(list.size()!=1||!list.first().url().isLocalFile())return false;
        ev->accept();
        if(ev->type()==QEvent::KeyPress&&!key->isAutoRepeat())showFile(list.first().url().toLocalFile(),view->window());
        return true;
    }
};
class Plugin : public QGenericPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QGenericPluginFactoryInterface_iid FILE "wayne.json")
public:
    QObject *create(const QString &,const QString &) override{
        if(QCoreApplication::applicationFilePath().section('/',-1)!="dolphin")return nullptr;
        auto p=new Peek;qApp->installEventFilter(p);return p;
    }
};
#include "peek.moc"
