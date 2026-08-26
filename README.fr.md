<p align="center">
  <img src="docs/ceiba.png" alt="Ceiba" width="200">
</p>

<h1 align="center">Ceiba</h1>

<p align="center">
  <strong>Cartes de foliage pour Blender : deposez une texture, obtenez une carte shadee, assemblez une grappe volumique, cintrez le profil, animez au vent, ou peignez de vraies plantes 3D sur des branches.</strong>
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp; <a href="README.fr.md">Français</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licence GPL-3.0-or-later" src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue"></a>
  <img alt="Blender 5.0+" src="https://img.shields.io/badge/Blender-5.0%2B-orange">
  <a href="../../actions/workflows/ci.yml"><img alt="CI" src="../../actions/workflows/ci.yml/badge.svg"></a>
  <a href="../../releases/latest"><img alt="Derniere version" src="https://img.shields.io/github/v/release/infinition/ceiba?display_name=tag"></a>
</p>

---

Ceiba transforme une texture de feuille ou de branche en carte de foliage
prête pour le jeu vidéo en un glisser-déposer, avec les décisions de
matériau qui prennent d'habitude un graphe de shader et quelques essais :
quel mode alpha survit à une animation de vent, comment éclairer les deux
faces d'une carte à une seule couche, comment une feuille en contre-jour
laisse passer la lumière.

| Étage | Ce qu'il décide | Où il agit |
| --- | --- | --- |
| Carte | mesh dimensionné a la texture, pivot au point d'attache de la branche | nouvel objet par image déposée |
| Matériau | mode alpha, éclairage recto-verso, translucidité, AO, normal, émission | par carte |
| Assemblage | duplique en grappe croix/étoile autour d'une base partagée | carte sélectionnée |
| Cintrage | angle rapide ou courbe de profil dessinée à la main | carte(s) sélectionnée(s) |
| Vent | balancement procédural, rafales, turbulence, frissonnement, phase par objet | modifier Geometry Nodes |
| Peinture 3D | disperse de vraies plantes 3D sur les branches d'un mesh | Weight Paint + Geometry Nodes |

Blender 5.0 minimum. Développé et vérifié sur Blender 5.2 LTS.

---

## Par où commencer

Glissez une texture directement dans la vue 3D. Une carte apparaît,
dimensionnée à l'image, avec un matériau complet déjà câblé. Les textures
compagnes situées à côté du fichier déposé (`_normal`, `_roughness`, `_ao`,
`_emission`, `_translucency`, `_alpha`...) sont détectées automatiquement
par suffixe de nom de fichier.

Si la branche ne s'attache pas au centre-bas de l'image, ouvrez-la dans
l'**Éditeur d'images**, onglet **Ceiba**, et cliquez le point d'attache. Il
devient l'origine de la carte et l'ancrage rigide du vent.

## Matériau

- **Alpha** : **Clip** (seuil binaire, aucun bruit temporel — le bon choix
  par défaut pour tout ce que le vent va animer), **Hashed** (bruité,
  propre uniquement sur une carte *statique* : EEVEE Next a besoin de
  plusieurs frames accumulées pour résoudre le motif de bruit, ce qu'un
  mesh déplacé à chaque frame par le modifier de vent ne laisse jamais
  converger), ou **Blend** (classique, artefacts de tri entre cartes
  superposées).
- **Éclairage recto-verso** sans dupliquer la géométrie : la normale est
  inversée sur les faces arrière directement dans le graphe de shader.
- **Translucidité** : un Translucent BSDF mélangé selon l'angle de vue, pour
  qu'une feuille en contre-jour laisse passer la lumière.
- Base Color × AO, Normal Map, Roughness, Émission, tous optionnels et
  détectés automatiquement depuis les textures compagnes.

## Assemblage et cintrage

**Assemblage en croix** : duplique la carte active autour de sa base
partagée, en éventail sur 180° ou en étoile sur 360°, avec variation de
rotation/échelle, fusion optionnelle en un seul objet.

**Cintrage** : un slider d'angle signé pour un arc convexe/concave rapide,
ou un profil de courbe dessiné à la main dans le panneau — le même widget
de courbe que Blender utilise pour l'exposition/la tonalité d'une image —
pour un cintrage qui n'est pas un arc uniforme.

## Vent

Un groupe Geometry Nodes (construit par l'add-on, pas dessiné à la main)
superpose un balancement principal, des rafales lentes, une turbulence
basse fréquence, un frissonnement haute fréquence, et une composante
latérale perpendiculaire à la direction du vent. Un attribut point
(`ceiba_sway`, distance au pivot) garde la zone proche du point d'attache
rigide pendant que le reste bouge. Chaque carte reçoit une phase aléatoire
indépendante, pour que des cartes identiques ne se balancent jamais en
synchro. Les sliders du panneau se répercutent en direct sur toutes les
cartes portant déjà le modifier.

## Peindre du foliage 3D sur les branches

Pour du volume qu'une carte plate ne peut pas donner : pointez Ceiba vers
une **Collection** d'objets plantes 3D, démarrez une couche de peinture sur
un mesh de branche, et peignez la densité avec le pinceau **Weight Paint**
natif de Blender — ajouter au pinceau, gommer avec Ctrl, rayon et falloff
sont l'outil natif, pas un moteur de brosse maison. Un groupe Geometry Nodes
disperse les instances avec un espacement Poisson-disk, masqué par le poids
peint, avec échelle/rotation/inclinaison aléatoires et alignement à la
normale de surface.

Supprimer une plante précisément : **Réaliser** convertit une couche en
géométrie réelle, puis en Edit Mode, survolez la plante, `L` pour
sélectionner l'îlot, `X` pour la supprimer — aucun outil de sélection
personnalisé nécessaire.

---

## Organisation du code

```
ceiba/
    blender_manifest.toml  manifeste de la plateforme Extensions
    __init__.py             bl_info, enregistrement des modules
    properties.py           PropertyGroups de scene (materiau, vent, assemblage, scatter)
    preferences.py           preferences de l'add-on
    utils.py                 detection de textures, mesh de carte + pivot, acces RNA multi-version
    material_builder.py      le graphe de shader, construit par carte
    geonodes_wind.py         construit le groupe Geometry Nodes "Ceiba Wind"
    geonodes_bend.py         construit le groupe Geometry Nodes "Ceiba Curve Bend"
    geonodes_scatter.py      construit le groupe Geometry Nodes "Ceiba Scatter"
    operators.py              toutes les actions : creer, assembler, cintrer, vent, peindre, realiser
    file_handler.py           import par glisser-deposer (bpy.types.FileHandler)
    pivot_picker.py           placement du pivot au clic dans l'Editeur d'images
    panels.py                 l'onglet lateral Ceiba
```

Les trois groupes Geometry Nodes sont construits par Python au premier
usage plutôt que livrés comme fichier `.blend` : rien à synchroniser entre
un asset binaire et le code qui le configure, et chaque socket qu'un
modifier lit est défini juste à côté du graphe qui le produit.

### Écrire pour Blender 5.x

Blender 5.0 a remplacé l'ancien stockage par ID-properties des entrées de
modifier Geometry Nodes (`modifier["Socket_id"] = value`) par des propriétés
RNA typées (`modifier.properties.inputs[...].value = ...`). Chaque endroit
qui écrit une entrée de modifier passe par `_set_gn_input()`, qui tente
d'abord le chemin 5.x puis retombe sur l'ancien, pour que le même code
puisse en principe tourner sur un Blender antérieur à 5.0 — non testé,
puisque seul 5.2 a été vérifié.

---

## Tests

```bash
blender --background --factory-startup --python tests/test_headless.py
```

Enregistrement, les trois groupes Geometry Nodes (sockets attendus, sortie
connectée), le graphe de matériau (câblage de l'alpha, sortie connectée),
la génération de mesh de carte et le calcul de pivot, et les opérateurs qui
n'ont pas besoin de fenêtre (assemblage en croix, vent, cintrage rapide et
par courbe). Le picker de pivot et le workflow de weight paint sont
interactifs par nature et sont vérifiés à la main. Sort en code non nul dès
la première rupture, donc utilisable en CI. La CI l'exécute sur Blender 5.0
et 5.2.

---

## Licence

GPL-3.0-or-later. Voir [LICENSE](LICENSE).
