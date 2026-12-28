package it.sensorlens.app

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ShellBridgeReadTest {
    @Test
    fun successCarriesTheFileText() {
        val obj = JSONObject(ShellBridge.readReply("4", true, """{"v":2}""", null))
        assertEquals("4", obj.getString("id"))
        assertTrue(obj.getBoolean("ok"))
        assertEquals("""{"v":2}""", obj.getString("text"))
        assertFalse(obj.has("reason"))
    }

    @Test
    fun backupTextWithMarkupRoundTrips() {
        val text = "quote \" slash \\ line\n</script>\u2028end"
        val encoded = ShellBridge.readReply("9", true, text, null)
        assertFalse(encoded.contains("</script>"))
        val obj = JSONObject(encoded)
        assertEquals("9", obj.getString("id"))
        assertTrue(obj.getBoolean("ok"))
        assertEquals(text, obj.getString("text"))
        assertFalse(obj.has("reason"))
    }

    @Test
    fun failureCarriesTheReason() {
        for (reason in listOf("cancelled", "too_large", "unreadable")) {
            val obj = JSONObject(ShellBridge.readReply("5", false, null, reason))
            assertFalse(obj.getBoolean("ok"))
            assertEquals(reason, obj.getString("reason"))
            assertFalse(obj.has("text"))
        }
    }
}
