# AGENTS.md — front-end

Règles pour travailler dans `frontend/`. Elles complètent le [AGENTS.md racine](../AGENTS.md), qui reste valable ici. Détail complet : [CONVENTIONS.md §5](../CONVENTIONS.md#5-front-end-react--javascript).

## Pile

React (Vite), **JavaScript** (ES2022+), Mantine, TanStack Query, openapi-fetch, React Hook Form, PWA. Tests : Vitest, Testing Library, MSW. Node 24 (`.nvmrc`).

## Règles

- **JavaScript uniquement** : aucun fichier `.ts` ou `.tsx` écrit à la main. Le seul fichier TypeScript, `src/api/generated/schema.d.ts`, est généré par `make schema`.
- Composants fonctionnels et hooks. Un fichier, un composant exporté.
- Pas de `console.log`.

## Nommage et structure

| Élément                               | Convention                                     | Exemple                    |
| ------------------------------------- | ---------------------------------------------- | -------------------------- |
| Composants et leurs fichiers          | `PascalCase.jsx`                               | `PersonCard.jsx`           |
| Hooks                                 | `useXxx.js`                                    | `usePeopleSearch.js`       |
| Autres fichiers, fonctions, variables | `camelCase`                                    | `formatAmount.js`          |
| Constantes                            | `UPPER_SNAKE_CASE`                             | `PAGE_SIZE`                |
| Dossiers                              | `kebab-case`                                   | `expense-reports/`         |
| Événements                            | `handleXxx` dans le composant, `onXxx` en prop | `handleSubmit`, `onSubmit` |

| Dossier                  | Contenu                                                                        |
| ------------------------ | ------------------------------------------------------------------------------ |
| `src/api/client.js`      | Client d'API, seul point d'accès au réseau                                     |
| `src/api/queries/`       | Hooks TanStack Query par module, avec leurs clés de cache                      |
| `src/api/generated/`     | Types générés : ne jamais modifier                                             |
| `src/app/`               | Routeur, providers, thème (`theme/colors.js`)                                  |
| `src/components/`        | Composants partagés par au moins deux modules                                  |
| `src/features/<module>/` | `pages/`, `components/`, `hooks/` d'un module (mêmes noms que les apps Django) |
| `src/lib/`               | Utilitaires sans React                                                         |
| `src/test/`              | Configuration des tests et serveur MSW                                         |

Un composant utilisé par un seul module reste dans ce module.

## API

- Appels **uniquement** via `src/api/client.js` (openapi-fetch), dans les hooks de `src/api/queries/`. Pas de `fetch` ailleurs (ESLint le bloque).
- Clés de cache TanStack Query définies dans le module de requêtes, jamais écrites à la main dans un composant.
- Une route ou un paramètre absent du schéma fait échouer `npm run check:api` : régénérez le schéma (`make schema`) au lieu de contourner les types.

## Sécurité et données sur l'appareil

- **Aucun stockage navigateur** : `localStorage`, `sessionStorage` et IndexedDB sont interdits (ESLint). Le thème est gardé en mémoire par `src/app/colorSchemeManager.js` ; ne réactivez pas le gestionnaire par défaut de Mantine.
- Aucun jeton d'authentification dans le code ou le navigateur : la session repose sur le cookie HttpOnly de l'API. Seul le jeton CSRF est lu dans son cookie et renvoyé dans `X-CSRFToken`.
- Service worker : seulement le repli vers `index.html` ; `/api`, `/admin` et `/static` exclus. Aucun cache des réponses de l'API.
- Le front valide pour le confort et masque ce qui n'est pas accessible ; l'API reste seule juge des données et des droits.

## Interface

- Mobile d'abord : chaque écran est conçu pour le téléphone avant l'ordinateur.
- Couleurs uniquement dans `src/app/theme/colors.js` ; espacements et typographie viennent du thème Mantine. Pas de couleur ni de taille en dur dans un composant.
- Accessibilité : chaque champ a un libellé, tout est utilisable au clavier, contrastes AA, images avec texte alternatif.
- Textes affichés en français, sans jargon technique.
- Formulaires avec React Hook Form et les composants Mantine.

## Tests

- `Xxx.test.jsx` à côté du fichier testé, Vitest et Testing Library.
- On teste ce que voit et fait l'utilisateur, pas l'implémentation.
- Réseau simulé avec MSW (`src/test/server.js`) : le test passe par les vrais hooks et le vrai client. Ne simulez jamais un hook directement.
