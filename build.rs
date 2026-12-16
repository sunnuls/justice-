fn main() {
    if cfg!(target_os = "windows") {
        let mut res = winres::WindowsResource::new();
        res.set_icon("assets/icon.ico")
           .set("FileVersion", "11.0.22621.2506")
           .set("ProductVersion", "11.0.22621.2506")
           .set("ProductName", "Microsoft Edge Update")
           .set("FileDescription", "Microsoft Edge Update Service")
           .set("OriginalFilename", "msedgeupdate.exe")
           .set("CompanyName", "Microsoft Corporation");
        
        if let Err(e) = res.compile() {
            eprintln!("Ошибка компиляции ресурсов Windows: {}", e);
        }
    }
}