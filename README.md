# ALICE

ALICE, Linux üzerinde çalışan modüler bir kişisel yapay zeka asistanı projesidir. İlk hedef; sesli komut, güvenli sistem işlemleri, farklı AI sağlayıcıları ve yeni yetenekler için uzun ömürlü bir temel mimari kurmaktır.

Bu ilk sürüm bilinçli olarak küçük tutulmuştur: terminalden başlar, config yükler, logging kurar ve genişletilebilir core servisleri hazır eder.

## Sürüm Notları

| Sürüm | Eklenenler |
|-------|------------|
| v0.1 | İlk yayın: terminal girişi, config, logging, genişletilebilir core servisler |
| v0.2 | Skill sistemi — `SkillManager` otomatik keşif ve yükleme |
| v0.3 | Kalıcı hafıza — SQLite tabanlı `MemoryManager` |
| v0.4 | AI Router — çoklu sağlayıcı yönetimi ve fallback |
| v0.5 | IntentParser & CommandRouter — komut anlama ve yönlendirme |
| v0.6 | Voice pipeline — STT/TTS (varsayılan kapalı, güvenli) |
| v0.7 | SystemSkill — güvenli Linux sistem bilgisi ve whitelist uygulama açma |

## Mimari

```text
ALICE/
├── main.py
├── config/
│   ├── settings.py
│   └── config.json
├── core/
│   ├── assistant.py
│   ├── ai_router.py
│   ├── command_router.py
│   ├── ai_engine.py
│   ├── intent_parser.py
│   ├── memory.py
│   ├── providers/
│   ├── security.py
│   └── logger.py
├── skills/
│   ├── base.py
│   ├── system/
│   ├── browser/
│   ├── spotify/
│   ├── coding/
│   └── files/
├── voice/
│   ├── speech_to_text.py
│   ├── text_to_speech.py
│   └── voice_manager.py
├── utils/
├── database/
├── requirements.txt
└── README.md
```

## Kurulum

Python 3.11 veya daha yeni bir sürüm önerilir.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Başarılı çalıştığında terminalde şu mesaj görünür:

```text
Merhaba, ALICE başlatıldı.
```

Log dosyası varsayılan olarak `database/alice.log` konumuna yazılır.

## Config

Temel ayarlar `config/config.json` içinden okunur. Environment variable ile override edilebilir:

- `ALICE_APP_NAME`
- `ALICE_ENVIRONMENT`
- `ALICE_DEBUG`
- `ALICE_LOG_LEVEL`
- `ALICE_LOG_FILE`
- `ALICE_AI_DEFAULT_PROVIDER`
- `ALICE_AI_OPENAI_ENABLED`
- `ALICE_AI_OPENAI_MODEL`
- `ALICE_AI_OPENROUTER_ENABLED`
- `ALICE_AI_OPENROUTER_MODEL`
- `ALICE_AI_GEMINI_ENABLED`
- `ALICE_AI_GEMINI_MODEL`
- `ALICE_AI_LOCAL_ENABLED`
- `ALICE_AI_LOCAL_MODEL`
- `ALICE_REQUIRE_CONFIRMATION`
- `ALICE_ALLOW_SHELL_EXECUTION`
- `ALICE_MEMORY_BACKEND`
- `ALICE_VOICE_ENABLED`
- `ALICE_VOICE_STT_PROVIDER`
- `ALICE_VOICE_TTS_PROVIDER`

AI sağlayıcıları için örnek pattern:

```bash
export ALICE_AI_GEMINI_ENABLED=true
export ALICE_AI_GEMINI_MODEL=gemini-pro
```

API anahtarları `.env` dosyasından veya shell environment içinden okunabilir:

```bash
OPENAI_API_KEY=
GEMINI_API_KEY=
OPENROUTER_API_KEY=
```

Başlangıç için `.env.example` dosyasındaki anahtarlar referans alınabilir.

## AI Router

ALICE v0.4 ile AI sağlayıcı seçimi `AIRouter` üzerinden yapılır. Router birden
fazla provider kaydedebilir, aktif provider seçebilir ve başarısız veya uygun
olmayan provider durumunda fallback deneyebilir.

Hazır provider altyapıları:

- OpenAI uyumlu provider: OpenAI ve benzeri `/v1/chat/completions` API'leri için.
- OpenRouter provider: OpenAI uyumlu provider üstünden ayrıştırılmış altyapı.
- Gemini provider: Gemini modelleri için genişletilebilir sınır.
- Local LLM provider: Ollama, llama.cpp veya benzeri yerel runtime'lar için.

Bu aşamada provider transport katmanı bilinçli olarak gerçek API çağrısı yapmaz;
ama `generate(prompt)` ve `is_available()` sözleşmesi hazırdır.

## Komut Yönlendirme

ALICE v0.5 ile kullanıcı mesajları önce `IntentParser` tarafından rule-based
olarak analiz edilir, sonra `CommandRouter` ilgili skill veya core servise
yönlendirir.

İlk desteklenen intentler:

- `system_status`: CPU, RAM ve temel sistem durumu için `system` skill'ine gider.
- `system_info`: OS, kernel, CPU, RAM, disk ve GPU bilgisi için `system` skill'ine gider.
- `list_processes`: çalışan uygulamaları güvenli biçimde listeler.
- `open_application`: config whitelist içinde tanımlı uygulamayı açar.
- `shutdown`: kapatma/yeniden başlatma gibi onay gerektiren işlemleri güvenlik katmanına taşır.
- `memory_save`: Kullanıcı bilgisini SQLite hafızaya kaydeder.
- `memory_search`: Hafızada kayıtlı kullanıcı bilgisini arar.

Örnekler:

```text
CPU durumumu göster
RAM kullanımımı kontrol et
Bunu hatırla: favori editörüm VS Code
Benim editörüm neydi?
Sistem bilgisini göster
Çalışan uygulamaları listele
VS Code aç
```

Kod içinden kullanım:

```python
result = assistant.handle_command("CPU durumumu göster")
```

## Linux System Control

ALICE v0.7 ile `SystemSkill`, Linux sistem bilgilerini okuyabilir ve güvenli
şekilde bazı sistem işlemlerini başlatabilir.

Desteklenen güvenli bilgiler:

- İşletim sistemi ve kernel
- CPU modeli ve CPU sayısı
- RAM kullanımı
- Disk kullanımı
- GPU bilgisi
- Çalışan process listesi

Uygulama açma yalnızca config whitelist üzerinden yapılır:

```json
"applications": {
  "vscode": "code",
  "steam": "steam",
  "firefox": "firefox",
  "browser": "brave"
}
```

Güvenlik kuralları:

- `shell=True` kullanılmaz.
- Kullanıcıdan gelen ham komut çalıştırılmaz.
- Sistem komutları whitelist ile sınırlandırılır.
- `SAFE` işlemler sistem bilgisi alma ve whitelist uygulama açmadır.
- Kapatma, yeniden başlatma ve dosya silme gibi işlemler onay gerektirir veya engellenir.

## Voice Pipeline

ALICE v0.6 ile ses sistemi modüler bir pipeline olarak eklendi:

```text
voice input
↓
SpeechToText.transcribe(audio)
↓
assistant.handle_command()
↓
TextToSpeech.speak(text)
```

Güvenlik için voice pipeline varsayılan olarak kapalıdır ve mikrofon sürekli
açık değildir. Ses işleme yalnızca kullanıcı tarafından manuel olarak
başlatılan tekil çağrılarda çalışır.

Config:

```json
"voice": {
  "enabled": false,
  "stt_provider": "local",
  "tts_provider": "local"
}
```

Mevcut provider altyapısı:

- STT: `mock`, `local`
- TTS: `mock`, `terminal`, `local`

`local` provider'lar şimdilik gerçek ses motoru bağlamaz; Whisper, Vosk, Piper
veya Coqui TTS gibi sistemler için genişletilebilir sınır hazırdır.

Kod içinden manuel kullanım:

```python
result = assistant.handle_voice_input(audio)
```

## Hafıza

ALICE v0.3 ile kalıcı hafıza SQLite üzerinde tutulur. Varsayılan veritabanı:

```text
database/alice.db
```

`MemoryManager` şu temel işlemleri sağlar:

- `save_memory()`
- `get_memory()`
- `search_memory()`
- `delete_memory()`
- `list_memories()`

Örnek:

```python
assistant.memory.save_memory(
    key="username",
    value="Yusuf",
    category="user",
)

memory = assistant.memory.get_memory("username")
```

## Geliştirme Yol Haritası

1. Core mimari: config, logging, memory, AI interface, güvenlik karar katmanı.
2. Skill sistemi: otomatik keşif, intent routing, skill metadata ve test altyapısı.
3. AI entegrasyonları: Gemini, OpenRouter ve local LLM sağlayıcıları.
4. Ses katmanı: speech-to-text ve text-to-speech sağlayıcıları.
5. Güvenli sistem işlemleri: komut önizleme, risk sınıflandırma, kullanıcı onayı ve audit log.
6. Kalıcı bellek: SQLite veya benzeri lokal veritabanı desteği.
7. Masaüstü entegrasyonları: KDE/Linux bildirimleri, browser, dosya sistemi ve geliştirme araçları.

## Yeni Skill Ekleme

Her skill `skills.base.Skill` sınıfından türemelidir:

```python
from skills.base import Skill


class ExampleSkill(Skill):
    name = "example"
    description = "Example ALICE skill"

    def execute(self, **kwargs):
        return "Skill çalıştı."
```

ALICE v0.2 ile skill'ler otomatik keşfedilir. Yeni bir yetenek eklemek için
`skills/` altında bir klasör ve Python modülü oluşturmak yeterlidir:

```text
skills/
└── example/
    ├── __init__.py
    └── example_skill.py
```

Başlangıçta `SkillManager`, `skills/` altındaki Python modüllerini tarar,
`Skill` sınıfından türeyen sınıfları yükler ve aktif skill listesini yönetir.
ALICE başlatıldığında aktif yetenekler terminalde gösterilir:

```text
Loaded skills: system
```
