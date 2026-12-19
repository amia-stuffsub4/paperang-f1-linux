"""Linux desktop application for the Paperang F1."""
from discovery import find_devices, bt_address
from printer import bluetooth, send, status, number
from raster import raster, render, test_strip

def gui(host=None):
    import gi, threading, io
    gi.require_version('Gtk', '4.0')
    from gi.repository import Gtk, Gdk, GLib
    app = Gtk.Application(application_id='local.paperang.F1Linux')

    def activate(app):
        win = Gtk.ApplicationWindow(application=app, title='Paperang F1 · Linux')
        win.set_default_size(550, 680)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for side in ('top', 'bottom', 'start', 'end'):
            getattr(box, 'set_margin_' + side)(18)
        win.set_child(box)
        msg = Gtk.Label(label='选择打印机和文件，预览后点击打印', wrap=True)
        box.append(msg)
        devices = Gtk.Box(spacing=8)
        targets = Gtk.ComboBoxText(hexpand=True)
        devices.append(targets)
        refresh = Gtk.Button(label='重新搜索')
        devices.append(refresh)
        box.append(devices)

        def populate(found):
            targets.remove_all()
            for ip, name in found:
                targets.append(ip, name + '  ·  ' + ip)
            if len(found) == 1:
                targets.set_active(0)
            elif found:
                msg.set_text('发现多台 F1，请选择目标打印机')
            else:
                msg.set_text('未发现 F1，请检查网络后重新搜索，或使用 --host 指定地址')

        def scan(*args):
            targets.remove_all()
            task(lambda: find_devices(host), populate)
        refresh.connect('clicked', scan)
        row = Gtk.Box(spacing=8)
        box.append(row)
        pic = Gtk.Picture(vexpand=True, can_shrink=True)
        box.append(pic)
        state = {'path': None, 'img': None}

        def task(fn, done):
            devices.set_sensitive(False)
            row.set_sensitive(False)
            go.set_sensitive(False)
            msg.set_text('处理中，请稍候…')

            def finish(value, error):
                devices.set_sensitive(True)
                row.set_sensitive(True)
                if error:
                    msg.set_text('未完成 · ' + error + '。请检查设备，避免重复提交。')
                else:
                    done(value)
                go.set_sensitive(state['img'] is not None)

            def run():
                try:
                    GLib.idle_add(finish, fn(), None)
                except Exception as e:
                    GLib.idle_add(finish, None, str(e))
            threading.Thread(target=run, daemon=True).start()

        def preview(im):
            state['img'] = im
            go.set_sensitive(True)
            small = im.copy()
            small.thumbnail((750, 920))
            buf = io.BytesIO()
            small.save(buf, format='PNG')
            pic.set_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(buf.getvalue())))
            msg.set_text('预览 · 仅打印当前一页' if im.height > 500 else '预览 · 测试条')

        def reload(*args):
            if state['path']:
                state['img'] = None
                pic.set_paintable(None)
                n = page.get_value_as_int()
                task(lambda: render(state['path'], n), preview)

        def select(*args):
            dlg = Gtk.FileChooserNative.new('选择 PDF 或图片', win, Gtk.FileChooserAction.OPEN, '打开', '取消')

            def picked(d, r):
                if r != Gtk.ResponseType.ACCEPT:
                    return
                path = d.get_file().get_path()
                if not path:
                    return
                state['path'] = None
                page.set_value(1)
                page.set_sensitive(path.lower().endswith('.pdf'))
                state['path'] = path
                reload()
            dlg.connect('response', picked)
            state['dialog'] = dlg
            dlg.show()

        def button(label, action):
            b = Gtk.Button(label=label, height_request=48, hexpand=True)
            b.connect('clicked', action)
            row.append(b)
            return b
        button('选择文件', select)
        row.append(Gtk.Label(label='页码'))
        page = Gtk.SpinButton.new_with_range(1, 9999, 1)
        page.set_sensitive(False)
        row.append(page)
        page.connect('value-changed', reload)

        def sample(*args):
            state['path'] = None
            page.set_sensitive(False)
            preview(test_strip())
        button('测试条', sample)
        button('蓝牙信息', lambda *_: task(lambda: bluetooth(bt_address()), msg.set_text))

        def submit(*args):
            ip = targets.get_active_id()
            if not ip:
                msg.set_text('请先选择一台打印机')
                return
            image = state['img']
            task(lambda: send(ip, raster(image)), msg.set_text)
        go = button('打印当前预览', submit)
        row.remove(go)
        box.append(go)
        go.add_css_class('suggested-action')
        go.set_sensitive(False)
        win.present()
        scan()
    app.connect('activate', activate)
    app.run([])


def main():
    import argparse
    from ipaddress import IPv4Address
    parser = argparse.ArgumentParser(description="Paperang F1 Linux 局域网打印")
    parser.add_argument("--host", type=IPv4Address, help="指定打印机 IPv4 地址")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="列出局域网 F1")
    mode.add_argument("--status", action="store_true", help="查询设备状态")
    mode.add_argument("--bluetooth", nargs="?", const="", metavar="MAC",
                      help="读取蓝牙型号和固件，可指定蓝牙地址")
    args = parser.parse_args()
    if args.bluetooth is not None:
        print(bluetooth(bt_address(args.bluetooth)))
    elif args.list or args.status:
        devices = find_devices(args.host)
        if not devices:
            raise RuntimeError("未发现 F1，请确认设备已联网或使用 --host")
        for ip, name in devices:
            if args.status:
                response = status(ip)
                if b"PP F1 Series" not in response:
                    raise ValueError("目标设备未返回 F1 型号")
                state = number(response, "printer-state")
                print(ip, name, {3: "空闲", 4: "忙碌", 5: "已停止"}.get(state, state))
            else:
                print(ip, name)
    else:
        gui(args.host)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(str(exc))
