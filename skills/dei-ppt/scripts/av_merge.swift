// 把分开下载的视频流和音频流合成一个 MP4（不重新编码，不需要 ffmpeg）。macOS 自带 swift 即可。
// 用法：swiftc -O av_merge.swift -o av_merge && ./av_merge v.mp4 a.m4a out.mp4
// 场景：yt-dlp 下 B 站视频时音视频是两个文件（-f <视频格式ID> 和 -f <音频格式ID> 各下一次）。
import AVFoundation
let a = CommandLine.arguments
guard a.count == 4 else { print("用法：av_merge <视频.mp4> <音频.m4a> <输出.mp4>"); exit(1) }
let comp = AVMutableComposition()
let v = AVURLAsset(url: URL(fileURLWithPath: a[1])), au = AVURLAsset(url: URL(fileURLWithPath: a[2]))
let sem = DispatchSemaphore(value: 0)
Task {
  do {
    let vt = try await v.loadTracks(withMediaType: .video)[0], at = try await au.loadTracks(withMediaType: .audio)[0]
    let dur = try await v.load(.duration), adur = try await au.load(.duration)
    let cv = comp.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
    try cv.insertTimeRange(CMTimeRange(start: .zero, duration: dur), of: vt, at: .zero)
    let ca = comp.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
    try ca.insertTimeRange(CMTimeRange(start: .zero, duration: CMTimeMinimum(dur, adur)), of: at, at: .zero)
    let ex = AVAssetExportSession(asset: comp, presetName: AVAssetExportPresetPassthrough)!
    ex.outputURL = URL(fileURLWithPath: a[3]); ex.outputFileType = .mp4
    await ex.export()
    print(ex.status == .completed ? "✓ \(a[3])" : "✗ \(String(describing: ex.error))")
  } catch { print("✗ \(error)") }
  sem.signal()
}
sem.wait()
