from pathlib import Path

path = Path("whisper.cpp/examples/whisper.android/app/src/main/java/com/whispercppdemo/ui/main/MainScreenViewModel.kt")
source = path.read_text(encoding="utf-8")

old_load = """            copyAssets()
            loadBaseModel()
            canTranscribe = true
"""
new_load = """            copyAssets()
            loadBaseModel()
            canTranscribe = whisperContext != null
            if (!canTranscribe) {
                printMessage("No Whisper model is installed. Add a model file under app/src/main/assets/models/ before transcription.\\n")
            }
"""
old_model = """        val models = application.assets.list("models/")
        if (models != null) {
            whisperContext = com.whispercpp.whisper.WhisperContext.createContextFromAsset(application.assets, "models/" + models[0])
            printMessage("Loaded model ${models[0]}.\\n")
        }
"""
new_model = """        val models = application.assets.list("models").orEmpty()
            .filter { it.endsWith(".bin", ignoreCase = true) }
            .sorted()
        val model = models.firstOrNull()
        if (model == null) {
            printMessage("No model found in assets/models.\\n")
            return@withContext
        }

        whisperContext = com.whispercpp.whisper.WhisperContext.createContextFromAsset(
            application.assets,
            "models/$model"
        )
        printMessage("Loaded model $model.\\n")
"""
if old_load not in source:
    raise SystemExit("Expected loadData block not found; upstream source changed.")
if old_model not in source:
    raise SystemExit("Expected loadBaseModel block not found; upstream source changed.")

source = source.replace(old_load, new_load, 1)
source = source.replace(old_model, new_model, 1)
path.write_text(source, encoding="utf-8")
print("Patched model discovery and disabled transcription controls when no model is loaded.")
