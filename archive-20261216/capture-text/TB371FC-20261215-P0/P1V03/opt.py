from pathlib import Path
s=Path('orig.java').read_text()
s=s.replace('import java.util.Arrays;', 'import java.security.MessageDigest;\nimport java.util.Arrays;\nimport java.util.HexFormat;')
s=s.replace('|| args[1].equals("--image-surface")', '|| args[1].equals("--hash-buffer")\n                || args[1].equals("--image-surface")')
s=s.replace('reader, pixels, captureFrames);','reader, pixels, captureFrames, args[1].equals("--hash-buffer"));')
s=s.replace('null, null, 0);','null, null, 0, false);')
s=s.replace('int captureFrames) throws Exception {','int captureFrames, boolean hashFrames) throws Exception {')
s=s.replace('byte[] row = pixels == null ? null : new byte[width];','byte[] row = pixels == null ? null : new byte[width];\n            MessageDigest hash = hashFrames ? MessageDigest.getInstance("SHA-256") : null;')
s=s.replace('writeImage(image, pixels, row,', 'writeImage(image, pixels, hash, row,')
s=s.replace('BufferedOutputStream output, byte[] row,','BufferedOutputStream output, MessageDigest hash,\n            byte[] row,')
s=s.replace('''                } else {
                    for (int x = 0; x < columns; x++) row[x] = data.get(offset + x * pixelStride);
                }
                output.write(row, 0, columns);''','''                } else if (index != 0 && pixelStride == 2) {
                    // Each chroma plane ends at its own last sample, not the next UV pair.
                    data.position(offset);
                    data.get(row, 0, 2 * columns - 1);
                    for (int x = 1; x < columns; x++) row[x] = row[x * 2];
                } else {
                    for (int x = 0; x < columns; x++) row[x] = data.get(offset + x * pixelStride);
                }
                if (hash == null) output.write(row, 0, columns);
                else hash.update(row, 0, columns);''')
s=s.replace('''                    System.out.printf("FRAME''','''                    if (hash != null) {
                        outputHash(pixels, hash);
                    }
                    System.out.printf("FRAME''')
s=s.replace('    private static void writeImage(','''    private static void outputHash(BufferedOutputStream out, MessageDigest hash) throws Exception {
        out.write(HexFormat.of().formatHex(hash.digest()).getBytes(java.nio.charset.StandardCharsets.US_ASCII));
        out.write('\\n');
    }

    private static void writeImage(''')
Path('VenusMediaCodecProbe.java').write_text(s)
s=Path('orig.py').read_text().replace('pix = test + ".yuv"','pix = test + ".sha256"').replace('--image-buffer','--hash-buffer')
a=s.index('        sz = w * h')
b=s.index('        expected = [',a)
s=s[:a]+'''        dig = shell("cat " + pix)
        (opts.results / (test + ".digest")).write_text(dig + "\\n")
        actual = dig.splitlines()
'''+s[b:]
Path('run.py').write_text(s)
