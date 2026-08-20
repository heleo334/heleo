import AVFoundation
import AppKit
import Foundation

guard CommandLine.arguments.count == 3 else {
    fputs("usage: swift extract_frame.swift input.mp4 output.jpg\n", stderr)
    exit(2)
}
let input = URL(fileURLWithPath: CommandLine.arguments[1])
let output = URL(fileURLWithPath: CommandLine.arguments[2])
let asset = AVURLAsset(url: input)
let generator = AVAssetImageGenerator(asset: asset)
generator.appliesPreferredTrackTransform = true
generator.maximumSize = CGSize(width: 1600, height: 1600)
let duration = CMTimeGetSeconds(asset.duration)
let seconds = duration.isFinite && duration > 0 ? min(max(duration * 0.35, 0.2), 2.5) : 0.5
do {
    let cg = try generator.copyCGImage(at: CMTime(seconds: seconds, preferredTimescale: 600), actualTime: nil)
    let rep = NSBitmapImageRep(cgImage: cg)
    guard let data = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.92]) else { exit(3) }
    try data.write(to: output)
} catch {
    fputs("frame extraction failed: \(error)\n", stderr)
    exit(1)
}
