// 在截图里找出某段文字的位置（macOS Vision OCR），输出 "x y w h"（像素，左上为原点），每处一行
// 编译：swiftc -O ocr_find.swift -o ocr_find
// 用法：./ocr_find <图片> <要找的文字>   例：./ocr_find 复盘.png 张三
import Vision; import AppKit
let a = CommandLine.arguments
guard a.count == 3, let img = NSImage(contentsOf: URL(fileURLWithPath: a[1])) else { print("用法：ocr_find <图片> <文字>"); exit(1) }
var r = CGRect(origin: .zero, size: img.size)
let cg = img.cgImage(forProposedRect: &r, context: nil, hints: nil)!
let W = Double(cg.width), H = Double(cg.height)
let req = VNRecognizeTextRequest(); req.recognitionLanguages = ["zh-Hans", "en-US"]; req.recognitionLevel = .accurate
try! VNImageRequestHandler(cgImage: cg).perform([req])
for o in req.results ?? [] {
  let c = o.topCandidates(1)[0]; let s = c.string; var i = s.startIndex
  while let rg = s.range(of: a[2], range: i..<s.endIndex) {
    if let b = try? c.boundingBox(for: rg) { let bb = b.boundingBox
      print(Int(bb.minX * W), Int((1 - bb.maxY) * H), Int(bb.width * W), Int(bb.height * H)) }
    i = rg.upperBound
  }
}
