/// The version of the build.
pub const VERSION: &str = "6.00.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "PlumeriaCF-Regular.ttf",
        include_bytes!("../files/PlumeriaCF-Regular.ttf"),
        "9cf9ca874b87c329a4655ef630b7ab13fdfd1af974e949d1c2a524b4ceb5d4dd",
    ),
    (
        "PlumeriaCF-Bold.ttf",
        include_bytes!("../files/PlumeriaCF-Bold.ttf"),
        "bb27fb8d55e2ac165a57a229a814036fd67960f31ed7ad6845b618f90345e3a9",
    ),
];
