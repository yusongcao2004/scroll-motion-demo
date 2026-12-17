# Scroll motion demo

[English](README.md) · [简体中文](README.zh-CN.md) · Deutsch

Ich öffne `index.html` direkt im Browser und scrolle nach unten und dann wieder nach oben. Die Seite hat zwei Orientierungspunkte, die man an derselben Scrollposition verfolgen kann. Ein roter Punkt dreht sich um einen Ring, und drei Kacheln gleiten und kippen über eine Linie. Beide Animationen nutzen CSS View Timelines. Das Grundlayout zeichnet die Formen im Ruhezustand, und das Stylesheet für reduzierte Bewegung hält den Punkt oben und die Kacheln aufrecht in der Mitte.

## Die Prüfungen ausführen

Im Ordner des Repositorys führe ich das mit einer POSIX-Shell und Python 3.9 oder neuer aus. Ich kann `PYTHON` auf den Pfad eines anderen Python-3-Interpreters setzen.

```sh
./tests/run.sh
```

Ich prüfe, welche Stylesheets die Seite lädt und welche animierte Klasse jede Szene nutzt. Für jede Klasse liest der Checker ihre Keyframes und sucht nach einer Regel für reduzierte Bewegung, die die Animation abschaltet und die animierten Eigenschaften zurücksetzt. Er kommt mit den CSS-Mustern in dieser Demo zurecht. Beliebiges CSS wertet er nicht aus.

Ein unvollständiges Stylesheet behalte ich als Fehlerbeispiel. Im selben Ordner führe ich diesen Befehl aus, um zu sehen, was passiert, wenn ich die Regel für reduzierte Bewegung der Kacheln weglasse.

```sh
python3 tools/check_motion.py motion.css tests/fixtures/incomplete.css
```

Das erwartete Ergebnis ist `FAIL: .tiles has no reduced-motion rule` mit Exit-Status 1. Der Test-Runner prüft beides.

## Screenshots vergleichen

Der Runner versucht außerdem, die Seite aufzunehmen, wenn Node.js, Playwright und ein passendes Chromium schon vorhanden sind. Das funktioniert offline und berücksichtigt `NODE_PATH`. Eine `SKIP:`-Zeile bedeutet, dass der Screenshot-Vergleich nicht gelaufen ist. Um die Bilder zu behalten, folge ich den Schritten in [capture.md](capture.md). Das gerenderte Ergebnis und das Touch-Scrolling auf einem Smartphone habe ich nicht verifiziert.
