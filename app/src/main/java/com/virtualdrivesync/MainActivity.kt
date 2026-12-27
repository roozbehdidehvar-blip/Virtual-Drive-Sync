package com.virtualdrivesync

import android.app.Activity
import android.os.Bundle
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import android.widget.*
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.io.File
import java.util.concurrent.Executors

class MainActivity : Activity() {
    private val worker = Executors.newSingleThreadExecutor()
    private lateinit var endpoint: EditText
    private lateinit var token: EditText
    private lateinit var status: TextView
    private val prefs by lazy { getSharedPreferences("settings", MODE_PRIVATE) }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(32,48,32,32) }
        endpoint = EditText(this).apply { hint = "https://your-relay.example"; setText(prefs.getString("url","")) }
        token = EditText(this).apply { hint = "Access token"; inputType = 129; setText(prefs.getString("token","")) }
        box.addView(TextView(this).apply { text = "Virtual Drive"; textSize = 26f })
        box.addView(endpoint); box.addView(token)
        box.addView(Button(this).apply { text = "Save settings"; setOnClickListener { save(); status.text = "Settings saved" } })
        box.addView(Button(this).apply { text = "Choose files to send"; setOnClickListener {
            save()
            startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                addCategory(Intent.CATEGORY_OPENABLE); type = "*/*"; putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true)
            }, 10)
        } })
        status = TextView(this).apply { text = "Choose files or share them to Virtual Drive." }; box.addView(status)
        setContentView(box)
        if (savedInstanceState == null) handleShare(intent)
    }
    private fun save() { prefs.edit().putString("url",endpoint.text.toString().trim().trimEnd('/')).putString("token",token.text.toString().trim()).apply() }
    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); setIntent(intent); handleShare(intent) }
    private fun handleShare(i: Intent) {
        if (i.action == Intent.ACTION_SEND || i.action == Intent.ACTION_SEND_MULTIPLE) {
            val list = mutableListOf<Uri>()
            i.clipData?.let { c -> for (n in 0 until c.itemCount) c.getItemAt(n).uri?.let { list.add(it) } }
            if (list.isEmpty()) {
                @Suppress("DEPRECATION")
                i.getParcelableExtra<Uri>(Intent.EXTRA_STREAM)?.let { list.add(it) }
            }
            if (list.isNotEmpty()) { save(); send(list.distinct()) }
        }
    }
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode,resultCode,data)
        if (requestCode == 10 && resultCode == RESULT_OK && data != null) {
            val list = mutableListOf<Uri>()
            data.clipData?.let { for (n in 0 until it.itemCount) list.add(it.getItemAt(n).uri) }
            data.data?.let { list.add(it) }
            send(list.distinct())
        }
    }
    private fun send(uris: List<Uri>) {
        val base = prefs.getString("url","") ?: ""
        val key = prefs.getString("token","") ?: ""
        if (!base.startsWith("https://") || key.isBlank()) { status.text = "Configure HTTPS relay and token first."; return }
        worker.execute {
            for (uri in uris) {
                var tmp: File? = null
                try {
                    var name = "file"
                    contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME),null,null,null)?.use { if (it.moveToFirst()) name = it.getString(0) ?: "file" }
                    runOnUiThread { status.text = "Sending: $name" }
                    val temp = File.createTempFile("upload", ".tmp", cacheDir)
                    tmp = temp
                    contentResolver.openInputStream(uri)!!.use { input -> temp.outputStream().use { input.copyTo(it) } }
                    val conn = URL(base + "/upload?name=" + URLEncoder.encode(name,"UTF-8")).openConnection() as HttpURLConnection
                    try {
                        conn.requestMethod = "POST"; conn.doOutput = true
                        conn.connectTimeout = 20000; conn.readTimeout = 120000
                        conn.setRequestProperty("Authorization","Bearer $key")
                        conn.setRequestProperty("Content-Type","application/octet-stream")
                        conn.setFixedLengthStreamingMode(temp.length())
                        conn.outputStream.use { out -> temp.inputStream().use { it.copyTo(out) } }
                        val code = conn.responseCode
                        if (code !in 200..299) error("HTTP $code")
                    } finally { conn.disconnect() }
                    runOnUiThread { status.text = "Sent: $name" }
                } catch (e: Exception) { runOnUiThread { status.text = "Failed: ${e.message}. Select file again to retry." } }
                finally { tmp?.delete() }
            }
        }
    }
}
