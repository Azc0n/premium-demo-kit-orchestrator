import UIKit

// Feed registered chat frames through the simulator's live UIKit compositor.
// The five strips are independent exposures, each with its own backdrop.
@main
final class ChannelGlass: UIResponder, UIApplicationDelegate {
    func application(_ application: UIApplication, configurationForConnecting session: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let config = UISceneConfiguration(name: nil, sessionRole: session.role)
        config.delegateClass = GlassScene.self
        return config
    }
}

final class GlassScene: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    private var backgrounds = [UIImageView]()
    private let controller = UIViewController()
    private var page = 0
    private var settled = 0
    private let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
    private var observer: CADisplayLink?
    private var count = 0
    private let row: CGFloat = 132
    private let top: CGFloat = 80
    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        let args = CommandLine.arguments
        count = Int(args[1])!
        let title = args[2]
        let win = UIWindow(windowScene: scene as! UIWindowScene)
        win.overrideUserInterfaceStyle = .light
        win.rootViewController = controller
        controller.view.backgroundColor = .white
        let s = win.bounds.width/402
        let box = UIView(frame: CGRect(x: 0, y: 0, width: 402, height: 810))
        box.transform = CGAffineTransform(scaleX: s, y: s)
        box.frame.origin = .zero
        controller.view.addSubview(box)
        window = win
        let iso = CGRect(x: 0, y: 0, width: 402, height: 218*402.0/780.0)
        for i in 0..<5 {
            var frame = iso
            frame.origin.y = top+CGFloat(i)*row
            let field = UIImageView(frame: frame)
            field.isUserInteractionEnabled = true
            field.contentMode = .scaleToFill
            backgrounds.append(field)
            box.addSubview(field)
            let caption = UILabel()
            caption.text = title
            caption.font = .systemFont(ofSize: 17, weight: .medium)
            caption.textAlignment = .center
            caption.adjustsFontSizeToFitWidth = true
            caption.minimumScaleFactor = 0.92
            let diameter: CGFloat = 40
            let width = max(164,min(250,ceil(caption.intrinsicContentSize.width)+22))
            for (x,w) in [(201-width/2,width),(334,diameter)] {
                let material = UIGlassEffect(style: .regular)
                let button = UIVisualEffectView(effect: material)
                button.frame = CGRect(x:x,y:iso.height-68,width:w,height:diameter)
                button.cornerConfiguration = .capsule()
                field.addSubview(button)
                if w > diameter {
                    caption.frame = button.bounds.insetBy(dx: 8,dy: 0)
                    button.contentView.addSubview(caption)
                } else {
                    let config = UIImage.SymbolConfiguration(pointSize: 19,weight: .regular)
                    let icon = UIImageView(image: UIImage(systemName:"magnifyingglass",withConfiguration:config))
                    icon.tintColor = .black
                    icon.center = CGPoint(x:20,y:20)
                    button.contentView.addSubview(icon)
                }
            }
        }
        win.makeKeyAndVisible()
        next()
        let link = CADisplayLink(target:self,selector:#selector(tick))
        observer = link
        link.add(to: .main, forMode: .common)
    }
    private func next() {
        let url = dir.appendingPathComponent("source-\(page).png")
        let image = UIImage(contentsOfFile: url.path)!.cgImage!
        for (i, field) in backgrounds.enumerated() {
            field.image = UIImage(cgImage:image.cropping(to:CGRect(x:0,y:218*i,width:780,height:218))!)
        }
        settled = page == 0 ? 24 : 5
    }
    @objc private func tick() {
        if settled > 0 {
            settled -= 1
            if settled == 0 {
                let url = dir.appendingPathComponent("ready-\(page)")
                try! Data().write(to: url, options: .atomic)
            }
        } else if FileManager.default.fileExists(atPath:dir.appendingPathComponent("next-\(page)").path) {
            page += 1
            if page == count { observer?.invalidate() } else { next() }
        }
    }
}
