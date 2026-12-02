// Face landmarks in image pixels, top-left origin: swift tools/cutout/face.swift IMAGE
// Prints the eye-line centre (the flyer's eye / cx), eye-to-mouth and pupil distance (face size).
import Foundation
import Vision
import AppKit
let img = NSImage(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))!
var rect = CGRect(origin: .zero, size: img.size)
let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
let W = Double(cg.width), H = Double(cg.height)
let req = VNDetectFaceLandmarksRequest()
try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
for f in req.results ?? [] {
    guard let lm = f.landmarks else { continue }
    func c(_ r: VNFaceLandmarkRegion2D?) -> (Double, Double) {
        let p = r!.pointsInImage(imageSize: CGSize(width: W, height: H))
        return (p.map { Double($0.x) }.reduce(0, +) / Double(p.count), H - p.map { Double($0.y) }.reduce(0, +) / Double(p.count))
    }
    let le = c(lm.leftPupil), re = c(lm.rightPupil), m = c(lm.outerLips)
    let ex = (le.0 + re.0) / 2, ey = (le.1 + re.1) / 2
    print(String(format: "eye_x %.1f eye_y %.1f  eye_to_mouth %.1f  pupils %.1f  size %.1f", ex, ey, m.1 - ey, abs(re.0 - le.0), sqrt((m.1 - ey) * abs(re.0 - le.0))))
}
