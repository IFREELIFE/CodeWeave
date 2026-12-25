// Load the pinned offline CLI relative to this file, never the caller's project.
const commands = new Set(['search', 'retrieve', 'list', 'legacy-scan', '--version', '--help']);
const args = process.argv.slice(2);
if (!commands.has(args[0]) || args.some(arg => arg.startsWith('--telemetry'))) {
  console.error('Use search, retrieve, list, legacy-scan, --version or --help. Telemetry is disabled.');
  process.exit(2);
}
process.env.DISABLE_TELEMETRY = '1';
process.env.ENABLE_FILE_LOGGING = 'false';
process.argv.splice(2, 0, '--telemetry=false');
await import('../../../vendor/modern-web-guidance/skills/modern-web-guidance/modern-web.mjs');
