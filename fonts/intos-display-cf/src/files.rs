/// The version of the build.
pub const VERSION: &str = "2.01.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "IntosDisplayCF-Regular.ttf",
        include_bytes!("../files/IntosDisplayCF-Regular.ttf"),
        "e61ea3feb16b943008ab5487e3d060493b608556729d27b5730c200616108b81",
    ),
    (
        "IntosDisplayCF-Bold.ttf",
        include_bytes!("../files/IntosDisplayCF-Bold.ttf"),
        "99ba5f15c493fce0be474f94976df04815128bcaca537879f9ae2f858c52f2a6",
    ),
    (
        "IntosDisplayCF-Italic.ttf",
        include_bytes!("../files/IntosDisplayCF-Italic.ttf"),
        "5cd63df4c2770f55a6d18bc87b9902dfa8e91fed8f909958c3ed925b386cbd8d",
    ),
];
