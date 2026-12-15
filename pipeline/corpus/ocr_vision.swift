// OCR of a PDF with macOS's Vision framework (no install): each page rendered by PDFKit at `scale` and read with
// VNRecognizeTextRequest (accurate, language correction off so numbers stay as printed). Prints the text page by page, a form feed
// between pages. Used by pipeline.corpus.derived_text for PDFs whose embedded text is unreadable (a broken font map).
// Usage: swift pipeline/corpus/ocr_vision.swift <file.pdf> <lang,lang> [scale] [first_page last_page]
import AppKit
import Foundation
import PDFKit
import Vision

let args = CommandLine.arguments
guard args.count >= 3, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else {
    FileHandle.standardError.write("usage: ocr_vision.swift <file.pdf> <langs> [scale] [first last]\n".data(using: .utf8)!)
    exit(2)
}
let langs = args[2].split(separator: ",").map(String.init)
let scale = args.count > 3 ? CGFloat(Double(args[3]) ?? 3.0) : 3.0
let first = args.count > 5 ? max(1, Int(args[4]) ?? 1) : 1
let last = args.count > 5 ? min(doc.pageCount, Int(args[5]) ?? doc.pageCount) : doc.pageCount

for i in (first - 1)..<last {
    guard let page = doc.page(at: i) else { continue }
    let box = page.bounds(for: .mediaBox)
    let w = Int(box.width * scale), h = Int(box.height * scale)
    guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { continue }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.scaleBy(x: scale, y: scale)
    page.draw(with: .mediaBox, to: ctx)
    guard let img = ctx.makeImage() else { continue }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    req.recognitionLanguages = langs
    try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
    // reading order: top to bottom, then left to right (Vision's boxes have the origin bottom-left)
    let obs = (req.results ?? []).sorted {
        abs($0.boundingBox.midY - $1.boundingBox.midY) > 0.01 ? $0.boundingBox.midY > $1.boundingBox.midY : $0.boundingBox.minX < $1.boundingBox.minX
    }
    let lines = obs.compactMap { $0.topCandidates(1).first?.string }
    print(lines.joined(separator: "\n"))
    if i < last - 1 { print("\u{0C}") }
}
