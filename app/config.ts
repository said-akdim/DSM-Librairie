import { Platform } from "react-native";

/* ══════════════════════════════════════
   CONFIG AUTOMATIQUE DSM
   - iPhone/Android → IP réseau local
   - Web (localhost) → localhost direct
══════════════════════════════════════ */

// Production : www.dsm.ma (serveur 167.235.80.70). Ne pas utiliser
// www.dsm.ma ici : Cloudflare y bloque les appels automatiques.
const ODOO_PROD = "https://backend.dsm.ma";

export const ODOO_URL = Platform.OS === "web"
  ? "http://localhost:8069"
  : ODOO_PROD;

export const WS_URL = Platform.OS === "web"
  ? "ws://localhost:8090"
  // Attention : le port 8090 n'est pas encore ouvert sur le serveur actuel.
  : "ws://backend.dsm.ma:8090";

export const ODOO_DB = "prod";

export default { ODOO_URL, WS_URL, ODOO_DB };
