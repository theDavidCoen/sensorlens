package it.sensorlens.app

import org.json.JSONObject

/**
 * Pure checks for the bridge messages. Every rejection has one of the codes
 * schema, size, mime, name, gesture, busy. io, cancel, cancelled, too_large and
 * unreadable are produced by the shell, not here.
 */
object BridgeValidator {
    val MIMES = setOf("application/json", "image/png", "image/jpeg", "image/webp")
    private val COLOR = Regex("^#[0-9A-Fa-f]{6}$")
    private val NAME = Regex("^[A-Za-z0-9._ -]{1,80}$")

    data class Decision(
        val ok: Boolean,
        val error: String? = null,
        val id: String? = null,
        val type: String? = null,
        val name: String? = null,
        val mime: String? = null,
        val bytes: ByteArray? = null,
        val text: String? = null,
        val color: String? = null,
    )

    fun check(raw: String, touchedRecently: Boolean, dialogPending: Boolean): Decision {
        if (raw.length > SiteConfig.MESSAGE_CAP) return Decision(false, "size")
        val obj = try {
            JSONObject(raw)
        } catch (_: Exception) {
            return Decision(false, "schema")
        }
        val id = if (obj.has("id")) obj.optString("id", "") else ""
        val type = obj.optString("type", "")
        if (type != "save" && type != "share" && type != "theme" && type != "read") {
            return Decision(false, "schema", id.ifEmpty { null }, type.ifEmpty { null })
        }
        if (type == "theme") {
            // Theme stays exempt from the touch window so the first paint can
            // sync the system bars before the user taps.
            val color = obj.optString("color", "")
            if (!COLOR.matches(color)) return Decision(false, "schema", id.ifEmpty { null }, type)
            return Decision(true, id = id.ifEmpty { null }, type = type, color = color)
        }
        if (type == "read") {
            if (!touchedRecently) return Decision(false, "gesture", id.ifEmpty { null }, type)
            if (dialogPending) return Decision(false, "busy", id.ifEmpty { null }, type)
            return Decision(true, id = id.ifEmpty { null }, type = type)
        }
        val mime = if (obj.has("mime")) obj.optString("mime", "") else ""
        val hasFile = obj.has("b64") && obj.optString("b64", "").isNotEmpty()
        if (type == "save" || hasFile) {
            if (mime !in MIMES) return Decision(false, "mime", id.ifEmpty { null }, type)
        }
        var bytes: ByteArray? = null
        if (type == "save" || hasFile) {
            val b64 = obj.optString("b64", "")
            bytes = decodeB64(b64) ?: return Decision(false, "schema", id.ifEmpty { null }, type)
            if (bytes.size > SiteConfig.MESSAGE_CAP) return Decision(false, "size", id.ifEmpty { null }, type)
        }
        if (type == "share" && !hasFile && !obj.has("text")) {
            return Decision(false, "schema", id.ifEmpty { null }, type)
        }
        val name = if (type == "save" || hasFile) sanitiseName(obj.optString("name", ""), mime) else null
        if ((type == "save" || hasFile) && (name == null || !NAME.matches(name))) {
            return Decision(false, "name", id.ifEmpty { null }, type)
        }
        if (!touchedRecently) return Decision(false, "gesture", id.ifEmpty { null }, type)
        if (dialogPending) return Decision(false, "busy", id.ifEmpty { null }, type)
        return Decision(
            ok = true,
            id = id.ifEmpty { null },
            type = type,
            name = name,
            mime = if (mime.isEmpty()) null else mime,
            bytes = bytes,
            text = if (obj.has("text")) obj.optString("text", "") else null,
            color = null,
        )
    }

    fun sanitiseName(raw: String?, mime: String): String {
        val cleaned = buildString {
            for (ch in raw.orEmpty()) {
                if (ch.isLetterOrDigit() || ch == '.' || ch == '_' || ch == ' ' || ch == '-') append(ch)
            }
        }.take(80)
        val blank = cleaned.isBlank() || cleaned.all { it == '.' || it == ' ' } || cleaned == "." || cleaned == ".."
        var stem = if (blank) "sensorlens" else cleaned.trim()
        val ext = when (mime) {
            "application/json" -> ".json"
            "image/png" -> ".png"
            "image/jpeg" -> ".jpg"
            "image/webp" -> ".webp"
            else -> ""
        }
        if (ext.isNotEmpty() && !stem.lowercase().endsWith(ext)) {
            val dot = stem.lastIndexOf('.')
            if (dot > 0) stem = stem.substring(0, dot)
            stem += ext
        }
        if (stem.length > 80 && ext.isNotEmpty()) {
            stem = stem.take(80 - ext.length) + ext
        }
        return stem
    }

    fun decodeB64(input: String): ByteArray? {
        val table = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        val clean = input.filter { !it.isWhitespace() && it != '=' }
        if (clean.any { table.indexOf(it) < 0 }) return null
        val out = ArrayList<Byte>(clean.length * 3 / 4)
        var buf = 0
        var bits = 0
        for (ch in clean) {
            buf = (buf shl 6) or table.indexOf(ch)
            bits += 6
            if (bits >= 8) {
                bits -= 8
                out.add(((buf shr bits) and 0xff).toByte())
            }
        }
        return out.toByteArray()
    }
}
