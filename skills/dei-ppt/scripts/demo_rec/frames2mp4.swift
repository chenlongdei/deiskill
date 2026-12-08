// 用法：frames2mp4 <frames.tsv: 路径\t时间戳秒> <out.mp4> <总时长秒>
import AVFoundation
import AppKit
let a = CommandLine.arguments
let lines = try! String(contentsOfFile: a[1]).split(separator: "\n").map { $0.split(separator: "\t") }
let frames = lines.map { (String($0[0]), Double($0[1])!) }
let total = Double(a[3])!
let first = NSImage(contentsOfFile: frames[0].0)!
var rect = NSRect(origin: .zero, size: first.size)
let cg0 = first.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
let W = cg0.width, H = cg0.height
let url = URL(fileURLWithPath: a[2]); try? FileManager.default.removeItem(at: url)
let w = try! AVAssetWriter(outputURL: url, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H,
  AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 8_000_000, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]])
input.expectsMediaDataInRealTime = false
let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
w.add(input); w.startWriting(); w.startSession(atSourceTime: .zero)
func buf(_ path: String) -> CVPixelBuffer {
  let img = NSImage(contentsOfFile: path)!; var r = NSRect(origin: .zero, size: img.size)
  let cg = img.cgImage(forProposedRect: &r, context: nil, hints: nil)!
  var pb: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &pb)
  CVPixelBufferLockBaseAddress(pb!, [])
  let ctx = CGContext(data: CVPixelBufferGetBaseAddress(pb!), width: W, height: H, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(pb!), space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue)!
  ctx.interpolationQuality = .high; ctx.draw(cg, in: CGRect(x: 0, y: 0, width: W, height: H))
  CVPixelBufferUnlockBaseAddress(pb!, []); return pb!
}
let fps = 25.0; var idx = 0; var lastIdx = -1; var cur: CVPixelBuffer? = nil; var n = 0
var t = 0.0
while t <= total {
  while idx + 1 < frames.count && frames[idx + 1].1 <= t { idx += 1 }
  if idx != lastIdx { cur = buf(frames[idx].0); lastIdx = idx }
  while !input.isReadyForMoreMediaData { usleep(2000) }
  ad.append(cur!, withPresentationTime: CMTime(value: CMTimeValue(n), timescale: CMTimeScale(fps)))
  n += 1; t = Double(n) / fps
}
input.markAsFinished(); let sem = DispatchSemaphore(value: 0)
w.finishWriting { sem.signal() }; sem.wait()
print("ok", a[2], n, "frames", W, "x", H, w.status.rawValue, w.error as Any)
