import sherpa_onnx, soundfile as sf, sys
d='sherpa-onnx-nemo-ctc-giga-am-russian-2024-10-24/'
rec=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=d+'model.int8.onnx',tokens=d+'tokens.txt',num_threads=4)
a,sr=sf.read(sys.argv[1],dtype='float32')
segs=[tuple(map(float,x.split('-'))) for x in sys.argv[2:]]
for a0,b0 in segs:
    s=rec.create_stream(); s.accept_waveform(sr,a[int(a0*sr):int(b0*sr)]); rec.decode_stream(s)
    r=s.result; words=[];w='';ws=None
    for tok,ts in zip(r.tokens,r.timestamps):
        if tok.startswith('▁') or tok==' ':
            if w: words.append(f"{ws+a0:.2f}:{w}")
            w=tok.replace('▁','');ws=ts
        else:
            if ws is None: ws=ts
            w+=tok
    if w: words.append(f"{ws+a0:.2f}:{w}")
    print(f"[{a0}-{b0}] {r.text}\n   {' '.join(words)}")
