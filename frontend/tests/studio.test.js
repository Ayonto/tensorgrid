import { test } from 'node:test'
import assert from 'node:assert/strict'
import { appendPage, emptyLog, measurements } from '../src/features/jobs/transcript.js'

const line = (sequence, stream, content) => ({ sequence, stream, content })

test('recognizes actual named metrics and preserves units, signs and exponents', () => {
  assert.deepEqual(measurements('epoch 1 | loss=0.283 lr=3.0e-4 val_acc: 91.2%'),
    { loss: '0.283', lr: '3.0e-4', val_acc: '91.2%' })
  assert.deepEqual(measurements('{"train_loss":0,"accuracy":.4, "val_loss": -2.5}'),
    { train_loss: '0', accuracy: '.4', val_loss: '-2.5' })
  assert.deepEqual(measurements('[0]\ttraining-mlogloss:0.73612'), { 'training-mlogloss': '0.73612' })
})

test('unrecognized text, worker messages, pip output and non-finite numbers yield no metrics', () => {
  const log = appendPage(emptyLog(), [
    line(1, 'worker', 'Preparing Python 3.11\n'), line(2, 'stdout', 'loss=12\n'),
    line(3, 'worker', 'Running train.py\n'), line(4, 'worker', 'loss=10\n'),
    line(5, 'stdout', 'epoch 9/20. File /loss=5.txt. --loss=7 GPU 12%\n'),
    line(6, 'stderr', 'loss=NaN lr=1e309 accuracy=1.0.3 progress=35%\n'),
  ])
  assert.deepEqual(log.metrics, {})
})

test('handles repeated pages, partial lines, ANSI color, stderr and final lines without a newline', () => {
  const initial = appendPage(emptyLog(), [
    line(1, 'worker', 'Running train.py\n'), line(2, 'stdout', 'loss=0.'),
    line(3, 'stderr', '\x1b[34mval_loss: 1.7\x1b[0m\r'),
  ])
  assert.deepEqual(initial.metrics, { val_loss: { value: '1.7', index: 2 } })
  const more = appendPage(initial, [
    line(3, 'stderr', 'val_loss=9\n'), line(4, 'stdout', '52\nloss 0.32\naccuracy=80%'),
  ])
  assert.equal(more.rows[1].text, 'loss=0.52')
  assert.deepEqual(more.metrics.loss, { value: '0.32', index: 3 })
  assert.equal(more.metrics.val_loss.value, '1.7')
  assert.equal(more.metrics.accuracy, undefined)
  assert.deepEqual(appendPage(more, [], true).metrics.accuracy, { value: '80%', index: 4 })
})
