// swift-tools-version: 6.1
import PackageDescription

// Xcode 26 can read project format 77 and SwiftPM 6.1 traits. Keep the engine's
// optional components explicit here instead of Xcode 27's project-only traits.
let package = Package(
    name: "StrimrPlayback",
    platforms: [.macOS(.v15), .iOS(.v18), .tvOS(.v18), .visionOS(.v1)],
    products: [.library(name: "StrimrPlayback", targets: ["StrimrPlayback"])],
    dependencies: [
        .package(
            url: "https://github.com/wunax/AetherEngine",
            revision: "1ea94973bd9b9be0bd7ae81992cc56fda8d5ce9c",
            traits: [.defaults, "DTSXObjectAudio", "TrueHDObjectAudio", "DolbyVisionStillReshaping"]
        )
    ],
    targets: [
        .target(
            name: "StrimrPlayback",
            dependencies: [.product(name: "AetherEngine", package: "AetherEngine")]
        )
    ]
)
