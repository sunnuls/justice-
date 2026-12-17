// rust | src/anti_vm.rs | runtime: Windows | цель: продвинутые проверки VM/sandbox через сырой FFI
#[cfg(windows)]
use std::arch::x86_64::_rdtsc;

#[cfg(windows)]
extern "system" {
    fn GetTickCount64() -> u64;
    fn GetPhysicallyInstalledSystemMemory(total_memory_in_kilobytes: *mut u64) -> i32;
    fn GetSystemInfo(lp_system_info: *mut SYSTEM_INFO);
    fn GetDiskFreeSpaceExW(
        lp_directory_name: *const u16,
        lp_free_bytes_available: *mut u64,
        lp_total_number_of_bytes: *mut u64,
        lp_total_number_of_free_bytes: *mut u64,
    ) -> i32;
}

#[cfg(windows)]
#[repr(C)]
struct SYSTEM_INFO {
    _w_processor_architecture: u16,
    _w_reserved: u16,
    _dw_page_size: u32,
    _lp_minimum_application_address: usize,
    _lp_maximum_application_address: usize,
    _dw_active_processor_mask: usize,
    dw_number_of_processors: u32,
    _dw_processor_type: u32,
    _dw_allocation_granularity: u32,
    _w_processor_level: u16,
    _w_processor_revision: u16,
}

/// RDTSC тайминг-проверка. В VM разница между двумя rdtsc вызовами аномально большая.
#[cfg(windows)]
pub fn check_rdtsc() -> bool {
    unsafe {
        let t1 = _rdtsc();
        let t2 = _rdtsc();
        let diff = t2 - t1;
        diff > 10000
    }
}

/// Проверка RAM. VM обычно имеют < 4GB.
#[cfg(windows)]
pub fn check_ram() -> bool {
    unsafe {
        let mut total_kb: u64 = 0;
        if GetPhysicallyInstalledSystemMemory(&mut total_kb) != 0 {
            let ram_gb = total_kb / (1024 * 1024);
            return ram_gb < 4;
        }
    }
    false
}

/// Проверка ядер CPU. VM часто имеют 1-2 ядра.
#[cfg(windows)]
pub fn check_cpu_cores() -> bool {
    unsafe {
        let mut info: SYSTEM_INFO = std::mem::zeroed();
        GetSystemInfo(&mut info);
        info.dw_number_of_processors < 2
    }
}

/// Проверка MAC-адресов на VM-вендоры.
#[cfg(windows)]
pub fn check_mac_addresses() -> bool {
    if let Ok(output) = std::process::Command::new("ipconfig")
        .args(["/all"])
        .output()
    {
        let text = String::from_utf8_lossy(&output.stdout).to_lowercase();
        let vm_macs = ["08:00:27", "00:0c:29", "00:50:56", "00:1c:42", "00:05:69"];
        for mac in vm_macs.iter() {
            if text.contains(mac) {
                return true;
            }
        }
    }
    false
}

/// Проверка специфичных процессов VM.
#[cfg(windows)]
pub fn check_vm_processes() -> bool {
    let vm_processes = [
        "vboxservice.exe", "vmtoolsd.exe", "vmwareuser.exe",
        "vmwaretray.exe", "xenservice.exe", "qemu-ga.exe",
    ];
    if let Ok(output) = std::process::Command::new("tasklist")
        .args(["/FO", "CSV"])
        .output()
    {
        let text = String::from_utf8_lossy(&output.stdout).to_lowercase();
        for proc in vm_processes.iter() {
            if text.contains(proc) {
                return true;
            }
        }
    }
    false
}

/// Проверка размера диска. VM часто имеют маленькие диски.
#[cfg(windows)]
pub fn check_disk_size() -> bool {
    unsafe {
        let c_drive: Vec<u16> = "C:\\\0".encode_utf16().collect();
        let mut free_bytes: u64 = 0;
        let mut total_bytes: u64 = 0;
        let mut total_free: u64 = 0;
        if GetDiskFreeSpaceExW(
            c_drive.as_ptr(),
            &mut free_bytes,
            &mut total_bytes,
            &mut total_free,
        ) != 0 {
            let disk_gb = total_bytes / (1024 * 1024 * 1024);
            return disk_gb < 64;
        }
    }
    false
}

/// Проверка реестра на VM-маркеры.
#[cfg(windows)]
pub fn check_registry() -> bool {
    use winreg::enums::*;
    use winreg::RegKey;
    let hklm = RegKey::predef(HKEY_LOCAL_MACHINE);
    let vm_keys = [
        "HARDWARE\\DEVICEMAP\\Scsi\\Scsi Port 0\\Scsi Bus 0\\Target Id 0\\Logical Unit Id 0",
        "SYSTEM\\ControlSet001\\Services\\vmdebug",
        "SYSTEM\\ControlSet001\\Services\\VBoxSF",
    ];
    for key in vm_keys.iter() {
        if hklm.open_subkey(key).is_ok() {
            return true;
        }
    }
    if let Ok(key) = hklm.open_subkey("HARDWARE\\DEVICEMAP\\Scsi\\Scsi Port 0\\Scsi Bus 0\\Target Id 0\\Logical Unit Id 0") {
        if let Ok(id) = key.get_value::<String, _>("Identifier") {
            let id_lower = id.to_lowercase();
            if id_lower.contains("vbox") || id_lower.contains("vmware") || id_lower.contains("qemu") {
                return true;
            }
        }
    }
    false
}

/// Главная функция: запускает все проверки. Возвращает true если обнаружена VM.
#[cfg(windows)]
pub fn is_vm() -> bool {
    check_rdtsc() || check_ram() || check_cpu_cores() ||
    check_mac_addresses() || check_vm_processes() ||
    check_disk_size() || check_registry()
}

#[cfg(not(windows))]
pub fn is_vm() -> bool { false }