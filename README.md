# Simulateur NMEA UDP

Ce projet est un simulateur de trames NMEA 0183 sur UDP, développé en Python avec Tkinter.

## Fonctionnalités

- Génération de trames NMEA :
    - `MWV` (Vent)
    - `VBW` (Vitesse Fond/Surface)
    - `DPT` / `DBT` (Profondeur)
    - `THS` / `HDT` (Cap)
    - `VTG` (Route et Vitesse)
    - `GLL` (Position Géo)
    - `ZDA` (Heure et Date)
- Transmission UDP (Unicast/Multicast).
- Interface graphique pour :
    - Configurer l'adresse IP et le Port de destination.
    - Activer/Désactiver chaque type de trame.
    - Modifier les valeurs des champs (Vitesse, Cap, Position, etc.) en temps réel.
    - Régler la fréquence d'envoi pour chaque trame.
    - Visualiser les données envoyées.

## Prérequis

- Python 3.8 ou supérieur.
- Les bibliothèques standard de Python (`tkinter`, `socket`, `threading`, `time`). Aucune installation de paquet tiers n'est nécessaire.

## Installation et Lancement

1.  Assurez-vous d'avoir Python installé.
2.  Clonez ou téléchargez ce dossier.
3.  Lancez l'application via le terminal :
    ```bash
    python main.py
    ```

## Utilisation

1.  **Configuration Réseau** :
    - Entrez l'adresse IP cible (ex: `127.0.0.1` pour local, ou une adresse multicast) et le port (ex: `10110`).
    - Cliquez sur "Start Server".

2.  **Configuration des trames** :
    - Pour chaque trame (ex: MWV), cochez la case "Enable".
    - Réglez la fréquence (Freq).
    - Modifiez les valeurs dans les champs (Angle, Vitesse, etc.).
    - Les trames commenceront à être envoyées immédiatement si le serveur est démarré.

3.  **Visualisation** :
    - La zone "Output Log" à droite affiche les trames générées.

## Structure du Code

- `main.py` : Point d'entrée.
- `src/gui.py` : Interface utilisateur Tkinter.
- `src/nmea_utils.py` : Logique de génération et checksum NMEA.
- `src/udp_sender.py` : Gestion de l'envoi UDP.
