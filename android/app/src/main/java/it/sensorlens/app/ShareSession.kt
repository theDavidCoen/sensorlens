package it.sensorlens.app

/**
 * The share sheet resolves only after a real pick. A resume with no pick waits 500 ms,
 * then answers abort once. A second resume does not answer again.
 */
class ShareSession {
    private var open = false
    private var answered = false
    private var resumeAt: Long? = null

    fun launched() {
        open = true
        answered = false
        resumeAt = null
    }

    fun picked(): String? {
        if (!open || answered) return null
        answered = true
        open = false
        return "ok"
    }

    fun resumed(now: Long): String? {
        if (!open || answered) return null
        val started = resumeAt ?: now.also { resumeAt = it }
        if (now - started >= SiteConfig.SHARE_DISMISS_MS) {
            answered = true
            open = false
            return "abort"
        }
        return null
    }

    fun isOpen(): Boolean = open && !answered
}
