# If a program has no Khorezmian or Turkmen translation, show the closest language, not English.
# uz@aios and tk@aios are rebuilt after every Debian update (aios-l10n): AIOS's translations
# first, then Debian's newer strings, Uzbek ones in the new alphabet.
case "${LANG:-}" in
  uz_UZ*@xorazm) export LANGUAGE="uz@xorazm:uz@aios:uz:tk@aios" ;;
  tk_TM*)        export LANGUAGE="tk@aios:tk:uz@xorazm:uz@aios" ;;
  uz_UZ*)        export LANGUAGE="uz@aios:uz:uz@xorazm" ;;
esac
