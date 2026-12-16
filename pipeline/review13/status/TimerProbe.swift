// Run the client's actual ContextMenuActionsComponent on a simulator with
// a defocused, recorded picker beneath it. All labels come from the client.
@main
final class TimerProbe: UIResponder, UIApplicationDelegate {
    func application(_ application: UIApplication, configurationForConnecting session: UISceneSession, options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let config = UISceneConfiguration(name: nil, sessionRole: session.role)
        config.delegateClass = ProbeScene.self
        return config
    }
}
final class ProbeScene: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    private let component = ComponentView<Empty>()
    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        let root = UIViewController()
        let window = UIWindow(windowScene: scene as! UIWindowScene)
        self.window = window
        window.rootViewController = root
        window.makeKeyAndVisible()
        let wallpaper = UIImageView(image: UIImage(contentsOfFile: Bundle.main.path(forResource:"Backdrop",ofType:"png")!))
        wallpaper.frame = root.view.bounds
        root.view.addSubview(wallpaper)
        let strings = defaultPresentationStrings
        let titles = [3600, 7200, 28800, 172800].map { setTimeoutForIntervalString(strings: strings, value: Int32($0)) } + [strings.EmojiStatusSetup_TimerOther]
        let entries = titles.enumerated().map { index, title in
            AnyComponentWithIdentity(id: index, component: AnyComponent(ContextMenuActionItem(title: title, action: { .none })))
        }
        let size = component.update(transition: .immediate, component: AnyComponent(ContextMenuActionsComponent(theme: defaultPresentationTheme, items: entries)), environment: {}, containerSize: root.view.bounds.size)
        let menu = component.view!
        menu.bounds = CGRect(origin: .zero, size: size)
        menu.center = CGPoint(x: root.view.bounds.midX, y: 316 + size.height / 2)
        root.view.addSubview(menu)
        if CommandLine.arguments.contains("--pressed") {
            (menu as? ContextMenuActionsComponent.View)?.selectTwoDays()
        }
    }
}

extension ContextMenuActionsComponent.View {
    fileprivate func selectTwoDays() { self.setHighlightedItem(id: 3) }
}
