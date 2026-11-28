/// The version of the build.
pub const VERSION: &str = "5.15.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ComicReliefCF-Regular.ttf",
        include_bytes!("../files/ComicReliefCF-Regular.ttf"),
        "aaac2b112902777afcb40f3092c672b34e8fbdc706a73d2e575963b00cb8150c",
    ),
    (
        "ComicReliefCF-Bold.ttf",
        include_bytes!("../files/ComicReliefCF-Bold.ttf"),
        "99d518ce12c584ed084cc2ce8c398cc0a8dd7231bbb16e040c91fc49de8bf10d",
    ),
    (
        "ComicReliefCF-Italic.ttf",
        include_bytes!("../files/ComicReliefCF-Italic.ttf"),
        "a636195ee6be0a281f64dc78d49208c5e558f36a6cf19964b0eb9c0b257b14ee",
    ),
    (
        "ComicReliefCF-BoldItalic.ttf",
        include_bytes!("../files/ComicReliefCF-BoldItalic.ttf"),
        "e9df497f52cf09b3e335658d0ddde0f73eaa93b8c0ebad8388119daece05ebff",
    ),
];
