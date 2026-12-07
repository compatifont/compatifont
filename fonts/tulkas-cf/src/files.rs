/// The version of the build.
pub const VERSION: &str = "7.05.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TulkasCF-Regular.ttf",
        include_bytes!("../files/TulkasCF-Regular.ttf"),
        "edd3a57d0369b3b8ec2e04a67cd6ddcee004783fd14094f641d8d235f8187e82",
    ),
    (
        "TulkasCF-Bold.ttf",
        include_bytes!("../files/TulkasCF-Bold.ttf"),
        "bc347c178ecdc6cdc069d7111c970da7fd3646ee866bd22ef9866fe4ab9892c1",
    ),
];
