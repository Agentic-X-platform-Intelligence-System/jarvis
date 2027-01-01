import { describe, expect, it } from 'vitest';
import { providerLabel } from './studio';

describe('provider labels', () => {
  it('labels direct and gateway providers', () => {
    expect(providerLabel('runway')).toBe('Runway');
    expect(providerLabel('google')).toBe('Google Veo');
    expect(providerLabel('fal')).toBe('fal gateway');
    expect(providerLabel('local')).toBe('local');
  });
});
