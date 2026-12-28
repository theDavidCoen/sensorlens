package it.sensorlens.app

/**
 * Supporting check for the emulator job. The runner reads /proc/net/tcp and tcp6.
 * Only the app uid is considered. The only allowed remote endpoints are the IPv4
 * loopback forms of 127.0.0.1 port 8443. An empty sample is a failure.
 */
object SocketFilter {
    const val IPV4 = "0100007F:20FB"
    const val IPV6_MAPPED = "0000000000000000FFFF00000100007F:20FB"
    const val IPV6_LOOPBACK = "00000000000000000000000001000000:20FB"

    data class Verdict(val ok: Boolean, val reason: String, val kept: Int)

    fun judge(lines: List<String>, uid: String): Verdict {
        if (uid.isEmpty()) return Verdict(false, "missing uid", 0)
        var kept = 0
        for (line in lines) {
            val parts = line.trim().split(Regex("\\s+"))
            if (parts.size < 8) continue
            if (parts[0] == "sl" || parts[1] == "local_address") continue
            val rowUid = parts.getOrNull(7) ?: continue
            if (rowUid != uid) continue
            val remote = parts[2]
            if (remote.endsWith(":0000") && remote.substringBefore(":").all { it == '0' }) continue
            if (remote.equals(IPV4, ignoreCase = true) || remote.equals(IPV6_MAPPED, ignoreCase = true)) {
                kept += 1
                continue
            }
            return Verdict(false, "forbidden remote $remote", kept)
        }
        if (kept == 0) return Verdict(false, "empty sample", 0)
        return Verdict(true, "ok", kept)
    }
}
