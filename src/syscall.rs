// rust | src/syscall.rs | runtime: Windows | цель: прямые системные вызовы
#[cfg(windows)]
use windows_sys::Win32::System::LibraryLoader::{GetModuleHandleA, GetProcAddress};

#[cfg(windows)]
pub fn get_syscall_number(func_name: &str) -> Option<u32> {
    unsafe {
        let ntdll = GetModuleHandleA(b"ntdll.dll\0".as_ptr());
        if ntdll == 0 { return None; }
        let name_c = format!("{}\0", func_name);
        let func_addr = GetProcAddress(ntdll, name_c.as_ptr())?;
        let bytes = std::slice::from_raw_parts(func_addr as *const u8, 8);
        if bytes[0] == 0xB8 {
            let number = u32::from_le_bytes([bytes[1], bytes[2], bytes[3], bytes[4]]);
            Some(number)
        } else {
            None
        }
    }
}

#[cfg(windows)]
pub unsafe fn direct_syscall(syscall_number: u32, args: &[usize]) -> isize {
    let result: isize;
    std::arch::asm!(
        "mov eax, {syscall:e}",
        "syscall",
        syscall = in(reg) syscall_number,
        in("rcx") args.get(0).copied().unwrap_or(0),
        in("rdx") args.get(1).copied().unwrap_or(0),
        in("r8") args.get(2).copied().unwrap_or(0),
        in("r9") args.get(3).copied().unwrap_or(0),
        lateout("rax") result,
        options(nostack)
    );
    result
}

#[cfg(not(windows))]
pub fn get_syscall_number(_func_name: &str) -> Option<u32> { None }

#[cfg(not(windows))]
pub unsafe fn direct_syscall(_syscall_number: u32, _args: &[usize]) -> isize { 0 }