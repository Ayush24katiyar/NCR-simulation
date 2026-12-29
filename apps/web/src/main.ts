import './style.css';
import { App } from './app/App';

const canvas = document.getElementById('scene');
const hudRoot = document.getElementById('hud-root');
const loading = document.getElementById('loading');
const loadingDetail = document.getElementById('loading-detail');

function showFatalError(error: unknown): void {
  const message = error instanceof Error ? error.message : String(error);
  console.error('[NCR] failed to start:', error);
  if (loading) {
    loading.classList.remove('hidden');
    loading.classList.add('error');
  }
  const kicker = loading?.querySelector<HTMLElement>('.loading-kicker');
  const title = loading?.querySelector<HTMLElement>('.loading-title');
  if (kicker) kicker.textContent = 'Failed to start';
  if (title) title.textContent = 'World streaming slice could not load';
  if (loadingDetail) {
    loadingDetail.textContent =
      `${message}\n\nCheck that WebGL2 is available and that maps/world.json and the start chunk were served, then reload.`;
  }
}

async function boot(): Promise<void> {
  if (!(canvas instanceof HTMLCanvasElement) || !hudRoot) {
    throw new Error('index.html is missing the #scene canvas or #hud-root element');
  }
  const app = new App({
    canvas,
    hudRoot,
    onProgress: (detail) => {
      if (loadingDetail) loadingDetail.textContent = detail;
    },
    onFirstFrame: () => loading?.classList.add('hidden'),
  });
  await app.start();
}

void boot().catch(showFatalError);
