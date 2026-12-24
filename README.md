# pyPhysArkanoid

Ein kleines 2D-Grundgerüst mit pygame-ce als Renderer und Box2D als Physik-Engine.

Die Klassen sind nach Verantwortlichkeiten getrennt:

- `PygameRenderer`: pygame-Initialisierung, Eingaben und Rendering
- `PhysicsWorld`: Box2D-Welt, Spielkörper und Simulation
- `Game`: Spiellogik, welche Renderer und Physik-Welt koordiniert
- `IPhysical` und `IRenderable`: abstrakte Interfaces für alle Spielentitäten
- `Entity`: gemeinsame Basisklasse aller Spielentitäten
- `Level`: erzeugt aus einer 10×13-Matrix oder einer UTF-8-Datei die Block- und Bounce-Line-Entitäten
- `Ball`, `Paddle`, `DynamicBlock`, `StaticBlock` und `Wall`: einzelne Entitätsmodule im Unterordner `entities/`
- Die obere Paddle-Fläche wird durch sieben Gerade mit Radius R angenähert
- `Game`: verwaltet Entitäten und meldet sie nach dem Observer-Muster an Renderer und Physik
- `CollisionEvent`: wird von der Physik ausgelöst und von `Game` interpretiert

## Start

```bash
sudo apt-get install swig
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/main.py
```

Die Steuerung erfolgt mit `A`/`D`, den Pfeiltasten oder der Maus. Das Ballobjekt
fällt bei einem Treffer unter die Spielfläche zurück in die Ausgangsposition.

## Tests

```bash
.venv/bin/python -m unittest discover -s test -v
```
