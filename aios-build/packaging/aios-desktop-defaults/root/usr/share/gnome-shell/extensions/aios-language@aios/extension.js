import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const LANGS = [
    {code: 'uz', label: 'UZ', name: 'Özbekçe', locale: 'uz_UZ.UTF-8', input: 0},
    {code: 'tk', label: 'TM', name: 'Türkmençe', locale: 'tk_TM.UTF-8', input: 1},
];
const TEXT = {
    uz: {title: 'Tizim tili', apply: 'Qöllaş üçün tizimdän çıqıng', logout: 'Hozir çıqiş', done: 'Til özgardi'},
    tk: {title: 'Ulgam dili', apply: 'Ulanmak üçin ulgamdan çykyň', logout: 'Indi çykmak', done: 'Dil üýtgedi'},
};

function currentCode() {
    const l = (GLib.getenv('LANGUAGE') || GLib.getenv('LC_MESSAGES') || GLib.getenv('LANG') || '').split(':')[0];
    return l.startsWith('tk') ? 'tk' : 'uz';
}

const Indicator = GObject.registerClass(
class AiosLanguage extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'AIOS language');
        this._code = currentCode();
        this._label = new St.Label({text: this._labelFor(this._code), y_align: 2, style_class: 'aios-lang-label'});
        const box = new St.BoxLayout({style_class: 'panel-status-menu-box'});
        box.add_child(new St.Icon({icon_name: 'preferences-desktop-locale-symbolic', style_class: 'system-status-icon'}));
        box.add_child(this._label);
        this.add_child(box);
        this._build();
    }

    _labelFor(code) {
        return LANGS.find(l => l.code === code).label;
    }

    _build() {
        this.menu.removeAll();
        const t = TEXT[this._code];
        this.menu.addMenuItem(new PopupMenu.PopupMenuItem(t.title, {reactive: false, style_class: 'popup-subtitle-menu-item'}));
        for (const lang of LANGS) {
            const item = new PopupMenu.PopupMenuItem(lang.name);
            item.setOrnament(lang.code === this._code ? PopupMenu.Ornament.DOT : PopupMenu.Ornament.NONE);
            item.connect('activate', () => this._choose(lang));
            this.menu.addMenuItem(item);
        }
        if (this._pending) {
            this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            const note = new PopupMenu.PopupMenuItem(TEXT[this._pending].apply, {reactive: false});
            this.menu.addMenuItem(note);
            const out = new PopupMenu.PopupMenuItem(TEXT[this._pending].logout);
            out.connect('activate', () => this._logout());
            this.menu.addMenuItem(out);
        }
    }

    _choose(lang) {
        if (lang.code === this._code && !this._pending)
            return;
        this._pending = lang.code === this._code ? null : lang.code;
        const proxy = (name, path, iface) => Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, 0, null, name, path, iface, null);
        try {   // the whole computer: new logins start in this language
            proxy('org.freedesktop.locale1', '/org/freedesktop/locale1', 'org.freedesktop.locale1')
                .call_sync('SetLocale', new GLib.Variant('(asb)', [[`LANG=${lang.locale}`, `LANGUAGE=`], false]), 0, -1, null);
        } catch (e) { logError(e, 'aios-language: SetLocale'); }
        try {   // this person: login screen and session
            const uid = GLib.getenv('UID') || `${new Gio.Credentials().get_unix_user()}`;
            const acc = proxy('org.freedesktop.Accounts', '/org/freedesktop/Accounts', 'org.freedesktop.Accounts');
            const path = acc.call_sync('FindUserById', new GLib.Variant('(x)', [Number(uid)]), 0, -1, null).deepUnpack()[0];
            proxy('org.freedesktop.Accounts', path, 'org.freedesktop.Accounts.User')
                .call_sync('SetLanguage', new GLib.Variant('(s)', [lang.locale]), 0, -1, null);
        } catch (e) { logError(e, 'aios-language: SetLanguage'); }
        try {   // keyboard: Uzbek (with Alt letters) or Turkmen first
            const s = new Gio.Settings({schema_id: 'org.gnome.desktop.input-sources'});
            s.set_uint('current', lang.input);
        } catch (e) { logError(e, 'aios-language: input source'); }
        Main.notify('AIOS', `${TEXT[lang.code].done}: ${lang.name}. ${TEXT[lang.code].apply}.`);
        this._build();
    }

    _logout() {
        Gio.DBus.session.call('org.gnome.SessionManager', '/org/gnome/SessionManager', 'org.gnome.SessionManager',
            'Logout', new GLib.Variant('(u)', [1]), null, Gio.DBusCallFlags.NONE, -1, null, null);
    }
});

export default class AiosLanguageExtension extends Extension {
    enable() {
        this._indicator = new Indicator();
        Main.panel.addToStatusArea('aios-language', this._indicator, 0, 'right');
    }

    disable() {
        this._indicator?.destroy();
        this._indicator = null;
    }
}
