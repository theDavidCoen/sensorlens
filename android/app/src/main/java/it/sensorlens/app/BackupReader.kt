package it.sensorlens.app

import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.nio.ByteBuffer
import java.nio.charset.CharacterCodingException
import java.nio.charset.CodingErrorAction

/**
 * Reads one backup or EXIF file. The cap is 256 KiB. One extra byte means the
 * file is too large, so the reader never returns a truncated document.
 */
object BackupReader {
    const val CAP = 256 * 1024

    data class Result(
        val ok: Boolean,
        val text: String? = null,
        val reason: String? = null,
    )

    fun fromPicker(cancelled: Boolean, stream: InputStream?): Result {
        if (cancelled) return Result(false, reason = "cancelled")
        return read(stream)
    }

    fun read(stream: InputStream?): Result {
        if (stream == null) return Result(false, reason = "unreadable")
        val out = ByteArrayOutputStream()
        val buf = ByteArray(8192)
        var total = 0
        try {
            while (true) {
                val n = stream.read(buf)
                if (n < 0) break
                if (n == 0) continue
                total += n
                if (total > CAP) return Result(false, reason = "too_large")
                out.write(buf, 0, n)
            }
        } catch (_: Exception) {
            return Result(false, reason = "unreadable")
        }
        val decoder = Charsets.UTF_8.newDecoder()
            .onMalformedInput(CodingErrorAction.REPORT)
            .onUnmappableCharacter(CodingErrorAction.REPORT)
        return try {
            var text = decoder.decode(ByteBuffer.wrap(out.toByteArray())).toString()
            if (text.startsWith("\uFEFF")) text = text.substring(1)
            Result(true, text = text)
        } catch (_: CharacterCodingException) {
            Result(false, reason = "unreadable")
        }
    }
}
