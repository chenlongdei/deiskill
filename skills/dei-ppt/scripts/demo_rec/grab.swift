// 从视频里取一帧高清 PNG（做 PPT 封面）：grab <视频.mp4> <秒> <输出.png>
import AVFoundation; import AppKit
let a = CommandLine.arguments; let g = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: a[1])))
g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
let im = try! g.copyCGImage(at: CMTime(seconds: Double(a[2])!, preferredTimescale: 600), actualTime: nil)
try! NSBitmapImageRep(cgImage: im).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[3]))
