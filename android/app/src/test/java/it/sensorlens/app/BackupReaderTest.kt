package it.sensorlens.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.IOException
import java.io.InputStream

class BackupReaderTest {
    @Test
    fun readsValidJson() {
        val json = """{"v":2,"owned":[]}"""
        val result = BackupReader.read(ByteArrayInputStream(json.toByteArray(Charsets.UTF_8)))
        assertTrue(result.ok)
        assertEquals(json, result.text)
    }

    @Test
    fun exactCapIsAccepted() {
        val bytes = ByteArray(BackupReader.CAP) { 'a'.code.toByte() }
        val result = BackupReader.read(ByteArrayInputStream(bytes))
        assertTrue(result.ok)
        assertEquals(BackupReader.CAP, result.text?.length)
    }

    @Test
    fun oneByteOverCapIsTooLarge() {
        val bytes = ByteArray(BackupReader.CAP + 1) { 'a'.code.toByte() }
        val result = BackupReader.read(ByteArrayInputStream(bytes))
        assertFalse(result.ok)
        assertEquals("too_large", result.reason)
        assertEquals(null, result.text)
    }

    @Test
    fun cancelledPickerIsCancelled() {
        val result = BackupReader.fromPicker(true, null)
        assertFalse(result.ok)
        assertEquals("cancelled", result.reason)
        assertEquals(null, result.text)
    }

    @Test
    fun utf8BomIsStripped() {
        val json = """{"v":2}"""
        val bytes = byteArrayOf(0xEF.toByte(), 0xBB.toByte(), 0xBF.toByte()) + json.toByteArray(Charsets.UTF_8)
        val result = BackupReader.read(ByteArrayInputStream(bytes))
        assertTrue(result.ok)
        assertEquals(json, result.text)
    }

    @Test
    fun missingStreamIsUnreadable() {
        val result = BackupReader.read(null)
        assertFalse(result.ok)
        assertEquals("unreadable", result.reason)
    }

    @Test
    fun brokenStreamIsUnreadable() {
        val stream = object : InputStream() {
            override fun read(): Int = throw IOException("broken")
        }
        val result = BackupReader.read(stream)
        assertFalse(result.ok)
        assertEquals("unreadable", result.reason)
    }

    @Test
    fun invalidUtf8IsUnreadable() {
        val result = BackupReader.read(ByteArrayInputStream(byteArrayOf(0xC3.toByte(), 0x28)))
        assertFalse(result.ok)
        assertEquals("unreadable", result.reason)
    }
}
