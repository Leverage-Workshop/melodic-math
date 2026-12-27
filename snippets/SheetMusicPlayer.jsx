export const SheetMusicPlayer = ({ abc, title = "Musical example" }) => {
  // Mintlify only allows local imports in snippets, so abcjs is loaded from a
  // pinned, integrity-checked CDN build instead of `import abcjs from "abcjs"`.
  const ABCJS_BASE = "https://cdn.jsdelivr.net/npm/abcjs@6.7.3";
  const SCRIPT_INTEGRITY =
    "sha384-7FwdlK0Td0gOOtFTcUymgFHmpCKEObB1/99Ddjh7jBsLNTJJWVUqZ90IDtMBQtdm";
  const STYLE_INTEGRITY =
    "sha384-eK1u60r2vqfWom2CLxO79qAvQKkjn5j1PjFslU5/+6gScaYuFJ92tkZ1N4z0hXbF";

  const paperRef = useRef(null);
  const audioRef = useRef(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!paperRef.current || !abc) return undefined;
    let cancelled = false;
    let synthControl = null;

    const loadAbcjs = () => {
      if (window.ABCJS) return Promise.resolve(window.ABCJS);
      // One shared promise, so several players on a page load the script once.
      if (!window.__abcjsLoader) {
        window.__abcjsLoader = new Promise((resolve, reject) => {
          const link = document.createElement("link");
          link.rel = "stylesheet";
          link.href = `${ABCJS_BASE}/abcjs-audio.css`;
          link.integrity = STYLE_INTEGRITY;
          link.crossOrigin = "anonymous";
          document.head.appendChild(link);

          const script = document.createElement("script");
          script.src = `${ABCJS_BASE}/dist/abcjs-basic-min.js`;
          script.integrity = SCRIPT_INTEGRITY;
          script.crossOrigin = "anonymous";
          script.onload = () => resolve(window.ABCJS);
          script.onerror = () => {
            window.__abcjsLoader = null;
            reject(new Error("Could not load the sheet music library"));
          };
          document.head.appendChild(script);
        });
      }
      return window.__abcjsLoader;
    };

    const render = async () => {
      try {
        const ABCJS = await loadAbcjs();
        if (cancelled || !paperRef.current) return;
        const [visualObj] = ABCJS.renderAbc(paperRef.current, abc.trim(), {
          responsive: "resize",
          add_classes: true,
        });
        if (visualObj.warnings) {
          setError(`ABC notation: ${visualObj.warnings.join("; ")}`);
          return;
        }
        if (!audioRef.current || !ABCJS.synth.supportsAudio()) return;
        synthControl = new ABCJS.synth.SynthController();
        synthControl.load(audioRef.current, null, {
          displayLoop: true,
          displayRestart: true,
          displayPlay: true,
          displayProgress: true,
        });
        // `false`: defer audio setup until the reader presses play.
        await synthControl.setTune(visualObj, false);
      } catch (err) {
        if (!cancelled) setError(err?.message || "Failed to render notation");
      }
    };

    setError(null);
    render();
    return () => {
      cancelled = true;
      if (synthControl) synthControl.pause();
    };
  }, [abc]);

  return (
    <div className="not-prose my-6 rounded-xl border border-zinc-200 dark:border-zinc-800 p-4 bg-white dark:bg-zinc-950">
      <div className="text-sm font-semibold mb-2 text-zinc-700 dark:text-zinc-300">
        {title}
      </div>
      <div ref={paperRef} className="overflow-x-auto bg-white text-black rounded-lg p-2" />
      <div ref={audioRef} className="mt-3" />
      {error && <p className="text-xs text-red-500 mt-2">{error}</p>}
    </div>
  );
};
