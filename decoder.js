const cubecode = require("cubecode");

// ============================================================
// CubeCode ASCII decoder
//
// Python sends a Cube Format object:
//
// {
//   cp: [...],
//   co: [...],
//   ep: [...],
//   eo: [...]
// }
//
// We:
//
//   Cube Format
//       ↓
//   cubecode.encodeCube()
//       ↓
//   CubeCode BigInt
//       ↓
//   Big-endian ASCII bytes
//       ↓
//   Text
//
// Example:
//
// "Shoot"
// ASCII:
// 53 68 6F 6F 74
//
// Integer:
// 358234419060
// ============================================================

const input = process.argv[2];


// ============================================================
// INPUT CHECK
// ============================================================

if (!input) {
    console.error(
        "[ERROR] No Cube Format was supplied."
    );

    process.exit(1);
}

let cubeState;

try {

    cubeState = JSON.parse(input);

} catch (error) {

    console.error(
        "[ERROR] Could not parse Cube Format JSON."
    );

    console.error(
        error.message
    );

    process.exit(1);
}


// ============================================================
// CUBE FORMAT CHECK
// ============================================================

if (
    !cubeState ||
    !Array.isArray(cubeState.cp) ||
    !Array.isArray(cubeState.co) ||
    !Array.isArray(cubeState.ep) ||
    !Array.isArray(cubeState.eo)
) {

    console.error(
        "[ERROR] Invalid Cube Format."
    );

    console.error(
        "[ERROR] Expected cp, co, ep and eo arrays."
    );

    process.exit(1);
}


if (
    cubeState.cp.length !== 8 ||
    cubeState.co.length !== 8 ||
    cubeState.ep.length !== 12 ||
    cubeState.eo.length !== 12
) {

    console.error(
        "[ERROR] Invalid Cube Format array lengths."
    );

    process.exit(1);
}


// ============================================================
// CUBECODE ENCODING
// ============================================================

try {

    console.log(
        "[INFO] Encoding cube state with CubeCode..."
    );

    const cubeCode = cubecode.encodeCube({
        cp: cubeState.cp,
        co: cubeState.co,
        ep: cubeState.ep,
        eo: cubeState.eo
    });


    // CubeCode MUST remain a BigInt.
    const cubeCodeString =
        cubeCode.toString();


    console.log(
        `[CUBECODE] ${cubeCodeString}`
    );


    // ========================================================
    // BIGINT → ASCII
    // ========================================================
    //
    // Convert CubeCode to hexadecimal.
    //
    // Example:
    //
    // 358234419060
    //
    // becomes:
    //
    // 53686f6f74
    //
    // which is:
    //
    // 53 68 6F 6F 74
    //
    // = "Shoot"
    // ========================================================

    let hex =
        cubeCode.toString(16);


    // A byte consists of two hex digits.
    if (hex.length % 2 !== 0) {
        hex = "0" + hex;
    }


    const bytes =
        Buffer.from(hex, "hex");


    // ========================================================
    // ASCII VALIDATION
    // ========================================================

    for (const byte of bytes) {

        if (byte > 127) {

            console.error(
                "[ERROR] CubeCode does not contain "
                + "pure 7-bit ASCII."
            );

            process.exit(1);
        }
    }


    // ========================================================
    // REMOVE ZERO TERMINATORS
    // ========================================================

    const decodedText =
        bytes
            .toString("ascii")
            .replace(/\0/g, "");


    // ========================================================
    // OUTPUT
    // ========================================================

    console.log(
        `[TEXT] ${decodedText}`
    );


    // IMPORTANT:
    //
    // Last line is machine-readable output for Python.
    //
    console.log(
        decodedText
    );

} catch (error) {

    console.error(
        "[ERROR] CubeCode encoding failed:"
    );

    console.error(
        error.message
    );

    process.exit(1);
}