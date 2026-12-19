/* eslint-disable */
/**
 * Dev-only. `npm start` loads this instead of package.json "proxy".
 *
 * The old catch-all proxy forwarded unknown SPA paths (hard refresh of
 * /owasp-top-10, /labs/:id, …) to FastAPI, which returned JSON 404.
 * Proxy only backend prefixes; webpack-dev-server historyApiFallback
 * serves index.html for the rest. Docker nginx already uses try_files.
 */
const { createProxyMiddleware } = require('http-proxy-middleware');

const target = process.env.REACT_APP_PROXY_TARGET || 'http://127.0.0.1:8000';

function restoreAuth(proxyReq, req) {
  const auth = req.headers.authorization || req.headers['x-auth-token'];
  if (auth) {
    proxyReq.setHeader('Authorization', auth);
  }
}

module.exports = function setupProxy(app) {
  const proxy = createProxyMiddleware({
    target,
    changeOrigin: true,
    // Support both http-proxy-middleware v2 (onProxyReq) and v3 (on.proxyReq).
    onProxyReq: restoreAuth,
    on: { proxyReq: restoreAuth },
  });
  app.use('/api', proxy);
  app.use('/media', proxy);
};
