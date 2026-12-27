// Public synthetic test only. The public fixture key cannot protect private data.
const fs = require('node:fs'), crypto = require('node:crypto'), assert = require('node:assert/strict')
const sha = data => crypto.createHash('sha256').update(data).digest()
const key = sha('PUBLIC FIXTURE ONLY')
const contract = sha(Buffer.concat([fs.readFileSync(__filename), fs.readFileSync('inputs.txt')]))
const size = 64 * 1024 * 1024
function open(blob, inputs) {
  const decipher = crypto.createDecipheriv('aes-256-gcm', key, blob.subarray(0,12))
  decipher.setAAD(inputs)
  decipher.setAuthTag(blob.subarray(12,28))
  const bytes = Buffer.concat([decipher.update(blob.subarray(28)),decipher.final()])
  assert.equal(bytes.length, size + 32)
  assert.deepEqual(sha(bytes.subarray(32)),bytes.subarray(0,32))
  return bytes.subarray(32)
}
function finish(bytes) {
  assert.equal(bytes.length,size)
  if (fs.readFileSync('downstream.txt','utf8').trim() === 'broken') {
    console.log('EXPECTED_FAILURE after checkpoint')
    process.exit(42)
  }
  assert.equal(fs.readFileSync('downstream.txt','utf8').trim(),'fixed')
  console.log('RESUMED bytes='+bytes.length+' digest='+sha(bytes).toString('hex'))
}
switch(process.argv[2]) {
  case 'prepare': {
    const data = crypto.createHash('shake256',{outputLength:size}).update(contract).digest()
    const iv = crypto.randomBytes(12), cipher=crypto.createCipheriv('aes-256-gcm',key,iv)
    cipher.setAAD(contract)
    const body=Buffer.concat([cipher.update(sha(data)),cipher.update(data),cipher.final()])
    fs.writeFileSync('checkpoint.bin',Buffer.concat([iv,cipher.getAuthTag(),body]),{flag:'wx'})
    console.log('PREPARED digest='+sha(data).toString('hex'))
    break
  }
  case 'finish': finish(open(fs.readFileSync('checkpoint.bin'),contract)); break
  case 'restore': {
    const blob=fs.readFileSync('checkpoint.bin')
    assert.throws(()=>open(blob,sha('changed input')))
    assert.throws(()=>open(blob.subarray(0,-1),contract))
    blob[100]^=1
    assert.throws(()=>open(blob,contract))
    blob[100]^=1
    console.log('REJECTED changed-input truncated corrupted')
    finish(open(blob,contract))
    break
  }
  default: throw Error('Invalid operation')
}
