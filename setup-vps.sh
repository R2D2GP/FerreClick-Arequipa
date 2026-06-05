#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# setup-vps.sh — Ferre Click: Instalación VPS
# ============================================================
# Ejecutar como root en el VPS (Hostinger).
# Uso: bash setup-vps.sh
#
# Prerequisito: ssh root@2.24.69.226 (ya conectado)
# ============================================================

echo ""
echo "╔═══════════════════════════════════════════════╗"
echo "║     Ferre Click — Setup VPS Hostinger        ║"
echo "╚═══════════════════════════════════════════════╝"
echo ""

# ── 1. Detectar SO ─────────────────────────────────────
if [ ! -f /etc/os-release ]; then
    echo "❌ Este script requiere Linux (Debian/Ubuntu)"
    exit 1
fi
. /etc/os-release
echo "✅ SO detectado: $ID $VERSION_ID"

# ── 2. Instalar Docker ─────────────────────────────────
if ! command -v docker &>/dev/null; then
    echo ""
    echo "📦 Instalando Docker..."
    apt-get update -qq
    apt-get install -y -qq ca-certificates curl
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/${ID}/gpg -o /etc/apt/keyrings/docker.asc
    chmod a+r /etc/apt/keyrings/docker.asc
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/${ID} $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
    apt-get update -qq
    apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-compose-plugin
    echo "✅ Docker instalado"
else
    echo "✅ Docker ya instalado: $(docker --version)"
fi

# ── 3. Instalar Tailscale ──────────────────────────────
if ! command -v tailscale &>/dev/null; then
    echo ""
    echo "🔗 Instalando Tailscale..."
    curl -fsSL https://tailscale.com/install.sh | sh
    echo ""
    echo "╔══════════════════════════════════════════════════╗"
    echo "║   🟢 IMPORTANTE: Conecta Tailscale ahora        ║"
    echo "║                                                ║"
    echo "║   Ejecuta en OTRA terminal (sin cerrar esta):   ║"
    echo "║     ssh root@2.24.69.226                        ║"
    echo "║     tailscale up                                ║"
    echo "║                                                ║"
    echo "║   Se abrirá un link en el navegador.           ║"
    echo "║   Inicia sesión con tu cuenta Tailscale.       ║"
    echo "║                                                ║"
    echo "║   Después, vuelve aquí y presiona ENTER.       ║"
    echo "╚══════════════════════════════════════════════════╝"
    read -r -p "Presiona ENTER después de conectar Tailscale..."
else
    echo "✅ Tailscale ya instalado"
    tailscale_status=$(tailscale status 2>&1 || true)
    if echo "$tailscale_status" | grep -q "Logged out"; then
        echo "⚠️  Tailscale no está conectado. Ejecuta: tailscale up"
        exit 1
    fi
    echo "✅ Tailscale conectado: $(tailscale ip -4)"
fi

# ── 4. Obtener IP de Tailscale ─────────────────────────
TAILSCALE_IP=$(tailscale ip -4 2>/dev/null || echo "")
if [ -z "$TAILSCALE_IP" ]; then
    echo "❌ No se pudo obtener la IP de Tailscale"
    exit 1
fi
echo "🌐 IP de Tailscale: $TAILSCALE_IP"

# ── 5. Configurar UFW (solo Tailscale + SSH) ──────────
echo ""
echo "🔒 Configurando firewall (UFW)..."
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow in on tailscale0
ufw allow 22/tcp
ufw --force enable
echo "✅ Firewall configurado — solo SSH + Tailscale"

# ── 6. Construir y levantar servicios ──────────────────
echo ""
echo "🐳 Construyendo imágenes Docker (esto tarda ~5 min la primera vez)..."
docker compose -f docker-compose.prod.yml --env-file .env.production build

echo ""
echo "🚀 Levantando servicios..."
docker compose -f docker-compose.prod.yml --env-file .env.production up -d

echo ""
echo "⏳ Esperando que PostgreSQL esté listo..."
sleep 10
docker compose -f docker-compose.prod.yml --env-file .env.production \
  exec -T postgres pg_isready -U ferre -d ferreclick

# ── 7. Resumen ─────────────────────────────────────────
echo ""
echo "╔═══════════════════════════════════════════════════╗"
echo "║   ✅  SETUP COMPLETADO                           ║"
echo "╚═══════════════════════════════════════════════════╝"
echo ""
echo "📋 Resumen:"
echo "   IP pública (SSH):  2.24.69.226"
echo "   IP Tailscale:      $TAILSCALE_IP"
echo ""
echo "📦 Servicios:"
docker compose -f docker-compose.prod.yml --env-file .env.production \
  ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"
echo ""
echo "📌 Próximos pasos EN TU PC:"
echo ""
echo "   1. Abre config.ini y pon la IP de Tailscale:"
echo "        ip = $TAILSCALE_IP"
echo ""
echo "   2. Abre .env.production y copia JWT_SECRET_KEY a tu .env local"
echo "      (para que los tokens locales y del VPS sean compatibles)"
echo ""
echo "   3. Puebla la base de datos con tus datos:"
echo "        python seed_vps.py"
echo ""
echo "   4. ¡Prueba el login desde el .exe!"
echo ""
