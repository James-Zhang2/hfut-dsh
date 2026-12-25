import Cocoa
import WebKit

let endpoint = URL(string: "https://webvpn.hfut.edu.cn/http/77726476706e69737468656265737421a1a013d2746126022a5bc7fec802/v1/chat/completions")!
let app = NSApplication.shared
app.setActivationPolicy(.regular)
let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1080, height: 740),
                      styleMask: [.titled, .closable, .resizable, .miniaturizable],
                      backing: .buffered, defer: false)
let web = WKWebView(frame: window.contentView!.bounds)
web.autoresizingMask = [.width, .height]
window.contentView!.addSubview(web)

final class Login: NSObject, WKNavigationDelegate, NSWindowDelegate {
    var returnedHome = false
    func windowWillClose(_ notification: Notification) { exit(1) }
    @objc func retry() { web.load(URLRequest(url: endpoint)) }

    func webView(_ view: WKWebView, didFinish navigation: WKNavigation!) {
        guard let url = view.url else { return }
        view.window?.title = url.host ?? "HFUT"
        guard url.scheme == "https", url.host == endpoint.host else { return }
        if ["", "/", "/portal", "/index"].contains(url.path), !returnedHome {
            returnedHome = true
            retry()
            return
        }
        guard url == endpoint else { return }
        view.evaluateJavaScript("document.body.innerText") { result, _ in
            guard let text = result as? String, text.contains("MethodNotAllowed") else { return }
            view.configuration.websiteDataStore.httpCookieStore.getAllCookies { cookies in
                let jar = URLSessionConfiguration.ephemeral.httpCookieStorage!
                let own = cookies.filter {
                    $0.domain.trimmingCharacters(in: CharacterSet(charactersIn: ".")) == endpoint.host
                }
                jar.setCookies(own, for: endpoint, mainDocumentURL: endpoint)
                let list = jar.cookies(for: endpoint) ?? []
                guard let cookie = HTTPCookie.requestHeaderFields(with: list)["Cookie"],
                      !cookie.isEmpty else { return }
                guard let value = ProcessInfo.processInfo.environment["HFUT_PIPE"],
                      let fd = Int32(value), fd > 2 else { exit(2) }
                FileHandle(fileDescriptor: fd).write(Data(cookie.utf8))
                exit(0)
            }
        }
    }
}
let login = Login()
window.delegate = login
web.navigationDelegate = login
let button = NSButton(title: "登录后继续", target: login, action: #selector(Login.retry))
let bar = NSTitlebarAccessoryViewController()
button.sizeToFit()
bar.view = button
bar.layoutAttribute = .right
window.addTitlebarAccessoryViewController(bar)
window.center()
window.makeKeyAndOrderFront(nil)
app.activate(ignoringOtherApps: true)
login.retry()
app.run()
