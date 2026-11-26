import test from 'node:test';
import assert from 'node:assert/strict';
import { MASTER_VIDEO_SERIES } from './episodes';

test('MASTER_VIDEO_SERIES contains exactly 10 comprehensive episodes', () => {
  assert.equal(MASTER_VIDEO_SERIES.length, 10);
});

test('Episodes are numbered sequentially from 1 to 10', () => {
  MASTER_VIDEO_SERIES.forEach((ep, index) => {
    assert.equal(ep.lessonNumber, index + 1);
    assert.ok(ep.title.length > 15, `Episode ${index + 1} has a sufficiently descriptive title`);
    assert.ok(ep.hook0to15s.length > 50, `Episode ${index + 1} has a strong spoken hook`);
    assert.ok(ep.sections.length >= 4, `Episode ${index + 1} has structured sections`);
    assert.ok(ep.leadMagnet.name.length > 5, `Episode ${index + 1} has a lead magnet`);
    assert.ok(ep.addressedComments.length >= 1, `Episode ${index + 1} addresses real audience comments`);
  });
});
