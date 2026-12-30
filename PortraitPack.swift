import Cocoa

// Download a fixed public catalog, never a list based on the user's matches.
final class PortraitPack: NSObject, URLSessionTaskDelegate {
    static let folder = FileManager.default.urls(for:.cachesDirectory,in:.userDomainMask)[0]
        .appendingPathComponent("local.decklantern.overlay/portraits",isDirectory:true)
    static func valid(_ key:String) -> Bool {
        key.range(of:"^[a-zA-Z0-9_]{1,100}$",options:.regularExpression) != nil
    }
    static func cached(_ key:String) -> URL? {
        guard valid(key) else { return nil }
        let path = folder.appendingPathComponent(key+".jpg")
        return FileManager.default.fileExists(atPath:path.path) ? path : nil
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }

    static func download(_ progress:@escaping @MainActor (Int,Int)->Void) async {
        guard let source = Bundle.main.url(forResource:"portraits",withExtension:"txt"),
              let text = try? String(contentsOf:source,encoding:.utf8) else {return}
        let keys = text.split(separator:"\n").map(String.init).filter(valid)
        try? FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)
        let config = URLSessionConfiguration.ephemeral
        config.httpShouldSetCookies = false
        config.timeoutIntervalForRequest = 10
        config.urlCache = nil
        let session = URLSession(configuration:config,delegate:PortraitPack(),delegateQueue:nil)
        defer { session.invalidateAndCancel() }
        for (i,key) in keys.enumerated() {
            if i%20==0 { await progress(i,keys.count) }
            if cached(key) != nil {continue}
            guard let url = URL(string:"https://art.hearthstonejson.com/v1/256x/"+key+".jpg"),
                  let (temp,response) = try? await session.download(from:url),
                  (response as? HTTPURLResponse)?.statusCode == 200,
                  let props = try? temp.resourceValues(forKeys:[.fileSizeKey]),
                  let size = props.fileSize, size < 512_000,
                  let data = try? Data(contentsOf:temp), data.starts(with:[0xff,0xd8,0xff]),
                  let image = CGImageSourceCreateWithData(data as CFData,nil),
                  let info = CGImageSourceCopyPropertiesAtIndex(image,0,nil) as? [String:Any],
                  let w = info[kCGImagePropertyPixelWidth as String] as? Int, w <= 512,
                  let h = info[kCGImagePropertyPixelHeight as String] as? Int, h <= 512 else {continue}
            try? data.write(to:folder.appendingPathComponent(key+".jpg"),options:.atomic)
        }
    }
}
