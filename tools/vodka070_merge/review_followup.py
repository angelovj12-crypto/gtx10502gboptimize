import sys
from pathlib import Path

EDITS = {
  "launcher/src-tauri/src/pcsetup.rs": [
    [
      "The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).",
      "The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified."
    ],
    [
      "The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.",
      "NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified."
    ]
  ],
  "launcher/src/locales/ar.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"زاد برنامج التشغيل الذاكرة المخصصة للمظللات في vodka.exe للحد من عمليات إعادة ضبط الجهاز بسبب الخطأ 0x887A0005.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"تم تعيين بت ملف تعريف ذاكرة المظلات في NVIDIA لـ vodka.exe. لم يتم التحقق من الحجم الفعلي.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"لا تزال الذاكرة المخصصة للمظللات في برنامج التشغيل بحجمها الافتراضي البالغ 512 ميغابايت. قد يُعاد ضبط بطاقات 8 غيغابايت مع ظهور الخطأ 0x887A0005.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"يتطلب تطبيق ملف تعريف ذاكرة المظلات في NVIDIA موافقة المسؤول. لم يتم التحقق من الحجم الفعلي.\","
    ]
  ],
  "launcher/src/locales/de.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"Der Treiber reserviert für vodka.exe mehr Shader-Speicher. Dadurch kommt es seltener zu GPU-Resets mit dem Fehler 0x887A0005.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"Das NVIDIA-Shader-Heap-Profilbit ist für vodka.exe gesetzt. Die tatsächliche Heap-Größe ist nicht verifiziert.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"Der Treiber reserviert standardmäßig 512 MB für Shader. Bei Grafikkarten mit 8 GB kann das zu einem GPU-Reset mit Fehler 0x887A0005 führen.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"Das Anwenden des NVIDIA-Shader-Heap-Profils erfordert Administratorrechte. Die tatsächliche Heap-Größe ist nicht verifiziert.\","
    ]
  ],
  "launcher/src/locales/es.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"El controlador reserva más memoria para los shaders de vodka.exe. Así se reducen los reinicios de la GPU con el error 0x887A0005.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"El bit del perfil de memoria de shaders de NVIDIA está configurado para vodka.exe. El tamaño real no está verificado.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"La memoria reservada para shaders del controlador tiene el valor predeterminado de 512 MB. En tarjetas de 8 GB, la GPU puede reiniciarse con el error 0x887A0005.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"La aplicación del perfil de NVIDIA requiere aprobación del administrador. El tamaño real de la memoria de shaders no está verificado.\","
    ]
  ],
  "launcher/src/locales/fr.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"Le tas de shaders du pilote est augmenté pour vodka.exe (moins de réinitialisations de périphérique 0x887A0005).\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"Le bit de profil du tas de shaders NVIDIA est défini pour vodka.exe. La taille réelle du tas n’est pas vérifiée.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"Le tas de shaders du pilote est à son défaut de 512 Mo : les cartes de 8 Go peuvent subir des réinitialisations de périphérique 0x887A0005.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"L’application du profil NVIDIA nécessite une autorisation administrateur. La taille réelle du tas de shaders n’est pas vérifiée.\","
    ],
    [
      "  \"GPU Driver Reset / Device Removed (0x887A0005): On NVIDIA, run Apply NVIDIA Profile in Settings -> Advanced (sets 2 GB shader heap). On 8 GB GPUs, use Series S and close browsers/overlays.\": \"Réinitialisation du pilote GPU / périphérique supprimé (0x887A0005) : sur NVIDIA, appliquez le profil NVIDIA dans Paramètres → Avancé (cela règle le tas de shaders à 2 Go). Sur les GPU de 8 Go, utilisez le profil Series S et fermez les navigateurs et les superpositions.\",",
      ""
    ]
  ],
  "launcher/src/locales/it.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"Il driver riserva più memoria agli shader di vodka.exe per ridurre i reset della GPU con errore 0x887A0005.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"Il bit del profilo heap shader NVIDIA è impostato per vodka.exe. La dimensione effettiva non è verificata.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"Il driver riserva agli shader i 512 MB predefiniti. Sulle schede da 8 GB possono verificarsi reset della GPU con errore 0x887A0005.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"L’applicazione del profilo NVIDIA richiede l’autorizzazione dell’amministratore. La dimensione effettiva non è verificata.\","
    ]
  ],
  "launcher/src/locales/ko.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"vodka.exe의 드라이버 셰이더 힙이 상향되어 있습니다 (0x887A0005 장치 재설정 감소).\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"vodka.exe의 NVIDIA 셰이더 힙 프로필 비트가 설정되었습니다. 실제 힙 크기는 확인되지 않았습니다.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"드라이버 셰이더 힙이 기본 512 MB 상태입니다: 8 GB 카드에서 0x887A0005 장치 재설정이 발생할 수 있습니다.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"NVIDIA 셰이더 힙 프로필 적용에는 관리자 권한이 필요합니다. 실제 힙 크기는 확인되지 않았습니다.\","
    ]
  ],
  "launcher/src/locales/pl.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"Sterownik przydziela więcej pamięci na shadery dla vodka.exe. Dzięki temu rzadziej dochodzi do resetów GPU z błędem 0x887A0005.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"Bit profilu sterty shaderów NVIDIA jest ustawiony dla vodka.exe. Rzeczywisty rozmiar nie został zweryfikowany.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"Sterownik ma domyślny limit pamięci shaderów 512 MB. Na kartach z 8 GB pamięci może dochodzić do resetów GPU z błędem 0x887A0005.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"Zastosowanie profilu NVIDIA wymaga zgody administratora. Rzeczywisty rozmiar sterty shaderów nie został zweryfikowany.\","
    ]
  ],
  "launcher/src/locales/pt-BR.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"O driver reserva mais memória para os shaders do vodka.exe. Isso reduz as reinicializações da GPU com o erro 0x887A0005.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"O bit do perfil de heap de shaders NVIDIA está definido para vodka.exe. O tamanho real não foi verificado.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"O espaço reservado para shaders no driver está no padrão de 512 MB. Em placas de 8 GB, isso pode causar reinicializações da GPU com o erro 0x887A0005.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"Aplicar o perfil NVIDIA requer aprovação do administrador. O tamanho real do heap de shaders não foi verificado.\","
    ]
  ],
  "launcher/src/locales/ru.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"Лимит памяти для шейдеров в драйвере повышен для vodka.exe. Это снижает вероятность сброса устройства с ошибкой 0x887A0005.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"Бит профиля памяти шейдеров NVIDIA установлен для vodka.exe. Фактический размер не проверен.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"Лимит памяти для шейдеров в драйвере — 512 МБ. На картах с 8 ГБ возможен сброс устройства с ошибкой 0x887A0005.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"Для применения профиля NVIDIA нужны права администратора. Фактический размер памяти шейдеров не проверен.\","
    ]
  ],
  "launcher/src/locales/tr.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"Sürücü, vodka.exe için shader belleğini artırdı. Böylece 0x887A0005 hatası nedeniyle aygıtın sıfırlanma sıklığı azalır.\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"vodka.exe için NVIDIA shader heap profil biti ayarlandı. Gerçek boyut doğrulanmadı.\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"Sürücünün shader bellek alanı varsayılan 512 MB değerinde. 8 GB kartlarda 0x887A0005 hatasıyla aygıt sıfırlanabilir.\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"NVIDIA profilini uygulamak için yönetici onayı gerekir. Gerçek shader heap boyutu doğrulanmadı.\","
    ]
  ],
  "launcher/src/locales/zh-CN.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"已提高 vodka.exe 的驱动着色器堆上限，可减少 0x887A0005 设备重置。\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"vodka.exe 的 NVIDIA 着色器堆配置位已设置，实际堆容量未经验证。\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"驱动着色器堆仍为默认的 512 MB；8 GB 显卡可能遇到 0x887A0005 设备重置。\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"应用 NVIDIA 着色器堆配置需要管理员授权，实际堆容量未经验证。\","
    ]
  ],
  "launcher/src/locales/zh-TW.ts": [
    [
      "  \"The driver's shader heap is raised for vodka.exe (fewer 0x887A0005 device resets).\": \"已提高 vodka.exe 的驅動著色器堆上限，可減少 0x887A0005 裝置重置。\",",
      "  \"The NVIDIA shader heap profile bit is set for vodka.exe. The actual heap size is not verified.\": \"vodka.exe 的 NVIDIA 著色器堆設定旗標已設定，實際堆容量未經驗證。\","
    ],
    [
      "  \"The driver's shader heap is at its default 512 MB: 8 GB cards can hit 0x887A0005 device resets.\": \"驅動著色器堆仍為預設的 512 MB；8 GB 顯示卡可能遇到 0x887A0005 裝置重設。\",",
      "  \"NVIDIA shader heap profile application needs administrator approval. The actual heap size is not verified.\": \"套用 NVIDIA 著色器堆設定需要系統管理員授權，實際堆容量未經驗證。\","
    ]
  ],
  "crates/larp-gpu/src/dlss.rs": [
    [
      "    own_sizes_at(OWN_TAKEN.load(Relaxed), width, height)",
      "    if upscaler() != OWN {\n        return None;\n    }\n    own_sizes_at(OWN_TAKEN.load(Relaxed), width, height)"
    ]
  ]
}

def main(root):
    pending = []
    for name, edits in EDITS.items():
        file = root / name
        text = file.read_text(encoding="utf-8")
        for before, after in edits:
            if text.count(before) != 1:
                raise RuntimeError(f"{name}: expected one source anchor: {before[:120]!r}")
            text = text.replace(before, after, 1)
        pending.append((file, text))
    for file, text in pending:
        file.write_text(text, encoding="utf-8", newline="\n")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
