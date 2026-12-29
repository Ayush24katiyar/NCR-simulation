/**
 * Keyboard and pointer state for the slice. Keys are tracked by KeyboardEvent.code
 * so WASD works on any layout. The app polls this once per frame; endFrame() clears
 * one-shot presses and must be called after every consumer has read them.
 */

const GAME_KEYS = new Set([
  'KeyW',
  'KeyA',
  'KeyS',
  'KeyD',
  'ArrowUp',
  'ArrowDown',
  'ArrowLeft',
  'ArrowRight',
  'Space',
  'KeyR',
  'KeyT',
]);

function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  return target.isContentEditable || target.tagName === 'INPUT' || target.tagName === 'TEXTAREA';
}

export class Input {
  private readonly down = new Set<string>();
  private readonly pressed = new Set<string>();
  private readonly surface: HTMLElement;
  private dragPointerId: number | null = null;
  private lastDragEndedAt = Number.NEGATIVE_INFINITY;

  constructor(surface: HTMLElement) {
    this.surface = surface;
    window.addEventListener('keydown', this.onKeyDown);
    window.addEventListener('keyup', this.onKeyUp);
    window.addEventListener('blur', this.onBlur);
    surface.addEventListener('pointerdown', this.onPointerDown);
    window.addEventListener('pointermove', this.onPointerMove);
    window.addEventListener('pointerup', this.onPointerUp);
    window.addEventListener('pointercancel', this.onPointerUp);
  }

  isDown(...codes: string[]): boolean {
    return codes.some((code) => this.down.has(code));
  }

  justPressed(...codes: string[]): boolean {
    return codes.some((code) => this.pressed.has(code));
  }

  /** True while a pointer gesture that started on the play surface is active. */
  get isDragging(): boolean {
    return this.dragPointerId !== null;
  }

  /** Milliseconds since the last orbit drag ended (0 while dragging, Infinity if never). */
  get msSinceDragEnd(): number {
    if (this.isDragging) return 0;
    return performance.now() - this.lastDragEndedAt;
  }

  endFrame(): void {
    this.pressed.clear();
  }

  dispose(): void {
    window.removeEventListener('keydown', this.onKeyDown);
    window.removeEventListener('keyup', this.onKeyUp);
    window.removeEventListener('blur', this.onBlur);
    this.surface.removeEventListener('pointerdown', this.onPointerDown);
    window.removeEventListener('pointermove', this.onPointerMove);
    window.removeEventListener('pointerup', this.onPointerUp);
    window.removeEventListener('pointercancel', this.onPointerUp);
  }

  private readonly onKeyDown = (event: KeyboardEvent): void => {
    if (isEditableTarget(event.target)) return;
    if (GAME_KEYS.has(event.code)) event.preventDefault();
    if (event.repeat) return;
    this.down.add(event.code);
    this.pressed.add(event.code);
  };

  private readonly onKeyUp = (event: KeyboardEvent): void => {
    this.down.delete(event.code);
  };

  private readonly onBlur = (): void => {
    this.down.clear();
    this.pressed.clear();
    this.dragPointerId = null;
  };

  private readonly onPointerDown = (event: PointerEvent): void => {
    if (event.pointerType === 'mouse' && event.button !== 0) return;
    this.dragPointerId = event.pointerId;
  };

  private readonly onPointerMove = (event: PointerEvent): void => {
    // The camera owns the drag itself; listening to moves keeps the pointer id reliable
    // when capture is released outside the canvas.
    if (this.dragPointerId !== null && event.pointerId === this.dragPointerId) {
      this.lastDragEndedAt = performance.now();
    }
  };

  private readonly onPointerUp = (event: PointerEvent): void => {
    if (this.dragPointerId !== null && event.pointerId === this.dragPointerId) {
      this.dragPointerId = null;
      this.lastDragEndedAt = performance.now();
    }
  };
}
