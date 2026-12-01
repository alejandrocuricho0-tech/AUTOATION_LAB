# Binance PaperLab

Panel web educativo, adaptable a móvil, para observar el mercado spot con datos públicos de Binance y practicar análisis sin conectar una cuenta.

## Qué incluye

- Precio, variación y volumen de 24 horas para BTC, ETH, BNB, SOL, XRP y DOGE frente a USDT.
- Velas históricas y actualizaciones en vivo mediante WebSocket público.
- Indicadores EMA 20, EMA 50, RSI 14 y ATR 14.
- Lectura descriptiva de contexto alcista, bajista o mixto; no genera órdenes ni recomendaciones.
- Backtest histórico de cruce EMA 20/50 con comisiones y deslizamiento estimados.
- Cartera ficticia local, con compra y venta simuladas y registro local.
- Alertas visuales de precio mientras la página permanece abierta.
- Pruebas automatizadas de indicadores y del motor histórico.
- Publicación automática en GitHub Pages mediante GitHub Actions.

## Seguridad y alcance

Este proyecto usa únicamente endpoints públicos de datos de mercado. No requiere API key, no solicita datos de cuenta y no contiene funciones para enviar órdenes, retirar activos, operar con margen o acceder a fondos reales.

El saldo inicial de 1.000 USDT es ficticio y se guarda en el almacenamiento local del navegador. El backtest es una prueba simplificada: las comisiones y el deslizamiento son supuestos, no necesariamente los costos reales de una operación.

Los indicadores se calculan a partir de datos históricos. No predicen el mercado ni garantizan resultados. Una simulación positiva no demuestra que una estrategia vaya a funcionar en el futuro.

## Datos de mercado

La aplicación obtiene velas y estadísticas públicas a través de:

- REST: https://data-api.binance.vision/api/v3
- WebSocket: wss://data-stream.binance.vision/stream

Documentación oficial de Binance:
- https://github.com/binance/binance-spot-api-docs
- https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md
- https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md

La conexión en vivo funciona mientras el panel está abierto y el dispositivo mantiene conexión a internet. No es un servicio de vigilancia permanente en segundo plano.

## Ejecutar en desarrollo

Necesitas Node.js 20 o superior para ejecutar las pruebas. Para servir el sitio estático localmente, desde esta carpeta:

~~~bash
npm test
python -m http.server 8000
~~~

Abre después http://localhost:8000.

Chart.js se carga desde jsDelivr. El sitio requiere conexión para descargar esa librería y consultar los datos públicos.

## Publicar con GitHub Pages

El workflow en .github/workflows/binance-paperlab-pages.yml prueba el código y publica la carpeta binance-paperlab cuando se actualiza.

1. En el repositorio, abre Settings → Pages.
2. En Build and deployment, selecciona GitHub Actions como fuente.
3. Entra en Actions y comprueba la ejecución del workflow Deploy Binance PaperLab.
4. Cuando termine correctamente, GitHub mostrará la dirección pública del sitio en Settings → Pages.

El proyecto está alojado dentro de la carpeta binance-paperlab del repositorio AUTOATION_LAB para no modificar los demás módulos.

## Privacidad

Las operaciones virtuales y las alertas se guardan en el almacenamiento local del navegador de ese dispositivo. No se envían a un servidor. Al borrar los datos del navegador, se pueden perder.

## Licencia

El código de este módulo se distribuye bajo MIT. Las marcas y servicios de terceros pertenecen a sus respectivos propietarios.