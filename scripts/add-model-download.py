from pathlib import Path

root = Path("whisper.cpp/examples/whisper.android")
vm_path = root / "app/src/main/java/com/whispercppdemo/ui/main/MainScreenViewModel.kt"
ui_path = root / "app/src/main/java/com/whispercppdemo/ui/main/MainScreen.kt"
manifest_path = root / "app/src/main/AndroidManifest.xml"

vm = vm_path.read_text(encoding="utf-8")
ui = ui_path.read_text(encoding="utf-8")
manifest = manifest_path.read_text(encoding="utf-8")

# Imports and observable download state.
vm = vm.replace(
    "import java.io.File\n",
    "import java.io.File\nimport java.net.HttpURLConnection\nimport java.net.URL\n",
    1
)
vm = vm.replace(
    "    var isRecording by mutableStateOf(false)\n        private set\n",
    "    var isRecording by mutableStateOf(false)\n        private set\n    var isDownloadingModel by mutableStateOf(false)\n        private set\n    var modelDownloadStatus by mutableStateOf(\"\")\n        private set\n",
    1
)

old_load = """            copyAssets()
            loadBaseModel()
            canTranscribe = whisperContext != null
            if (!canTranscribe) {
                printMessage("No Whisper model is installed. Add a model file under app/src/main/assets/models/ before transcription.\\n")
            }
"""
new_load = """            copyAssets()
            loadBaseModel()
            canTranscribe = whisperContext != null
            if (!canTranscribe) {
                modelDownloadStatus = "No model installed. Download the multilingual Tiny model to begin."
                printMessage("No Whisper model is installed.\\n")
            }
"""
if old_load not in vm:
    raise SystemExit("Expected safe loadData block missing.")
vm = vm.replace(old_load, new_load, 1)

start = vm.index("    private suspend fun loadBaseModel()")
end = vm.index("\n    fun benchmark()", start)
replacement = """    private suspend fun loadBaseModel() = withContext(Dispatchers.IO) {
        printMessage("Loading model...\\n")
        val localModels = modelsPath.listFiles()
            ?.filter { it.isFile && it.extension.equals("bin", ignoreCase = true) }
            ?.sortedBy { it.name }
            .orEmpty()
        val localModel = localModels.firstOrNull()
        if (localModel != null) {
            whisperContext = WhisperContext.createContextFromFile(localModel.absolutePath)
            printMessage("Loaded local model ${localModel.name}.\\n")
            return@withContext
        }

        val assetsModels = application.assets.list("models").orEmpty()
            .filter { it.endsWith(".bin", ignoreCase = true) }
            .sorted()
        val assetModel = assetsModels.firstOrNull()
        if (assetModel != null) {
            whisperContext = WhisperContext.createContextFromAsset(
                application.assets,
                "models/$assetModel"
            )
            printMessage("Loaded bundled model $assetModel.\\n")
        } else {
            printMessage("No model found in local storage or app assets.\\n")
        }
    }

    fun downloadTinyModel() = viewModelScope.launch {
        if (isDownloadingModel || whisperContext != null) return@launch
        isDownloadingModel = true
        modelDownloadStatus = "Preparing download..."
        try {
            val modelFile = withContext(Dispatchers.IO) {
                modelsPath.mkdirs()
                val target = File(modelsPath, "ggml-tiny.bin")
                val partial = File(modelsPath, "ggml-tiny.bin.part")
                val connection = (URL("https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.bin").openConnection() as HttpURLConnection).apply {
                    connectTimeout = 15000
                    readTimeout = 30000
                    instanceFollowRedirects = true
                    requestMethod = "GET"
                }
                try {
                    connection.connect()
                    if (connection.responseCode !in 200..299) {
                        throw IllegalStateException("Model server returned HTTP ${connection.responseCode}")
                    }
                    val expected = connection.contentLengthLong
                    if (expected <= 1_000_000L) {
                        throw IllegalStateException("Invalid model download size.")
                    }
                    var received = 0L
                    connection.inputStream.use { input ->
                        partial.outputStream().buffered(64 * 1024).use { output ->
                            val buffer = ByteArray(64 * 1024)
                            while (true) {
                                val count = input.read(buffer)
                                if (count < 0) break
                                output.write(buffer, 0, count)
                                received += count
                                val percent = (received * 100 / expected).toInt().coerceIn(0, 100)
                                withContext(Dispatchers.Main) {
                                    modelDownloadStatus = "Downloading multilingual Tiny model: $percent%"
                                }
                            }
                        }
                    }
                    if (received != expected) {
                        throw IllegalStateException("Incomplete download: $received of $expected bytes.")
                    }
                    if (target.exists() && !target.delete()) {
                        throw IllegalStateException("Cannot replace existing model file.")
                    }
                    if (!partial.renameTo(target)) {
                        throw IllegalStateException("Cannot finalize downloaded model.")
                    }
                    target
                } catch (e: Exception) {
                    partial.delete()
                    throw e
                } finally {
                    connection.disconnect()
                }
            }
            modelDownloadStatus = "Download complete. Loading model..."
            withContext(Dispatchers.IO) {
                whisperContext = WhisperContext.createContextFromFile(modelFile.absolutePath)
            }
            canTranscribe = whisperContext != null
            modelDownloadStatus = if (canTranscribe) {
                "Multilingual Tiny model ready. You can now record speech."
            } else {
                "Model downloaded but could not be loaded."
            }
            printMessage(modelDownloadStatus + "\\n")
        } catch (e: Exception) {
            Log.w(LOG_TAG, "Model download failed", e)
            modelDownloadStatus = "Download failed: ${e.localizedMessage ?: "unknown error"}"
            printMessage(modelDownloadStatus + "\\n")
        } finally {
            isDownloadingModel = false
        }
    }
"""
vm = vm[:start] + replacement + vm[end:]

# UI: expose download state and action.
ui = ui.replace(
    "        messageLog = viewModel.dataLog,\n",
    "        messageLog = viewModel.dataLog,\n        canDownloadModel = !viewModel.canTranscribe && !viewModel.isDownloadingModel,\n        isDownloadingModel = viewModel.isDownloadingModel,\n        modelDownloadStatus = viewModel.modelDownloadStatus,\n        onDownloadModelTapped = viewModel::downloadTinyModel,\n",
    1
)
ui = ui.replace(
    "    messageLog: String,\n",
    "    messageLog: String,\n    canDownloadModel: Boolean,\n    isDownloadingModel: Boolean,\n    modelDownloadStatus: String,\n    onDownloadModelTapped: () -> Unit,\n",
    1
)
ui = ui.replace(
    "            MessageLog(messageLog)\n",
    """            if (canDownloadModel || isDownloadingModel) {
                Button(
                    onClick = onDownloadModelTapped,
                    enabled = canDownloadModel,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(if (isDownloadingModel) "Downloading model..." else "Download multilingual Tiny model (~75 MB)")
                }
                if (modelDownloadStatus.isNotBlank()) {
                    Text(modelDownloadStatus, modifier = Modifier.padding(top = 8.dp))
                }
            }
            MessageLog(messageLog)
""",
    1
)

if 'android.permission.INTERNET' not in manifest:
    manifest = manifest.replace(
        '    <uses-permission android:name="android.permission.RECORD_AUDIO" />',
        '    <uses-permission android:name="android.permission.RECORD_AUDIO" />\n    <uses-permission android:name="android.permission.INTERNET" />',
        1
    )

# Run CPU-heavy native inference away from Android's main/UI thread.
old_transcribe = """            val text = whisperContext?.transcribeData(data)
            val elapsed = System.currentTimeMillis() - start
"""
new_transcribe = """            val text = withContext(Dispatchers.Default) {
                whisperContext?.transcribeData(data)
            }
            val elapsed = System.currentTimeMillis() - start
"""
if old_transcribe not in vm:
    raise SystemExit("Expected transcribeAudio inference block missing; upstream source changed.")
vm = vm.replace(old_transcribe, new_transcribe, 1)

vm_path.write_text(vm, encoding="utf-8")
ui_path.write_text(ui, encoding="utf-8")
manifest_path.write_text(manifest, encoding="utf-8")
print("Added on-demand multilingual Tiny model download, size verification, atomic finalization, local model loading, and UI status.")
