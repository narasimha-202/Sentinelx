const LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'te', name: 'Telugu' },
  { code: 'hi', name: 'Hindi' },
  { code: 'ta', name: 'Tamil' },
  { code: 'kn', name: 'Kannada' },
  { code: 'es', name: 'Spanish' },
]

export default function LanguageSelector({ selected, onChange }) {
  function toggle(code) {
    if (selected.includes(code)) {
      onChange(selected.filter((c) => c !== code))
    } else {
      onChange([...selected, code])
    }
  }

  return (
    <div className="flex flex-wrap gap-2">
      {LANGUAGES.map((lang) => (
        <button
          type="button"
          key={lang.code}
          onClick={() => toggle(lang.code)}
          className={`px-3 py-1.5 rounded-full text-sm border transition ${
            selected.includes(lang.code)
              ? 'bg-sentinel-500 text-white border-sentinel-500'
              : 'bg-white text-slate-600 border-slate-300 hover:border-sentinel-500'
          }`}
        >
          {lang.name}
        </button>
      ))}
    </div>
  )
}
