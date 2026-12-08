// 视频取帧，拼成九宫格看录屏效果：peek <视频.mp4> <秒,秒,...> <输出.png>
import AVFoundation; import AppKit
let a = CommandLine.arguments; let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let g = AVAssetImageGenerator(asset: asset); g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero; g.maximumSize = CGSize(width: 640, height: 360)
let ts = a[2].split(separator: ",").map { Double($0)! }
var imgs: [CGImage] = []
for t in ts { imgs.append(try! g.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil)) }
let cols = 3, rows = (imgs.count + 2) / 3
let ctx = CGContext(data: nil, width: 640*cols, height: 360*rows, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
for (i, im) in imgs.enumerated() { ctx.draw(im, in: CGRect(x: (i%cols)*640, y: (rows-1-i/cols)*360, width: 640, height: 360)) }
let rep = NSBitmapImageRep(cgImage: ctx.makeImage()!); try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[3]))
