from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtWidgets import QApplication, QComboBox

from .i18n import LANGUAGES, resolve_language, tr, use_language


def system_language():
    system = QLocale.system()
    tags = system.uiLanguages()
    return resolve_language('system', tags[0] if tags else system.name())


def activate(preference):
    code = resolve_language(preference, system_language())
    use_language(code)
    app = QApplication.instance()
    previous = getattr(app, '_qt_language', None)
    if previous is not None:
        app.removeTranslator(previous)
    translator = QTranslator()
    locale = QLocale({'pt': 'pt_BR', 'zh': 'zh_CN'}.get(code, code))
    directory = QLibraryInfo.path(QLibraryInfo.TranslationsPath)
    if translator.load(locale, 'qtbase', '_', directory):
        app.installTranslator(translator)
    app._qt_language = translator
    return code


def language_picker(preference, callback):
    picker = QComboBox()
    picker.setAccessibleName(tr('Idioma'))
    picker.setToolTip(tr('Idioma'))
    picker.addItem(tr('Sistema') + ' · ' + LANGUAGES[system_language()], 'system')
    for key, name in LANGUAGES.items():
        picker.addItem(name, key)
    picker.setCurrentIndex(max(0, picker.findData(preference)))
    picker.activated.connect(lambda index: callback(picker.itemData(index)))
    return picker
