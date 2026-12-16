class SpeechPCM extends AudioWorkletProcessor {
  constructor() {
    super();
    this.queue=[];
    this.offset=0;
    this.available=0;
    this.finished=false;
    this.buffering=true;
    this.port.onmessage=({data})=>{
      if(data==='end')this.finished=true;
      else {this.queue.push(data);this.available+=data.length;}
    };
  }
  process(_inputs,outputs) {
    const channel=outputs[0][0];
    if(this.buffering){
      if(this.available<sampleRate*.2&&!this.finished)return true;
      this.buffering=false;
      if(this.available)this.port.postMessage('playing');
    }
    let index=0;
    while(index<channel.length&&this.available){
      const head=this.queue[0];
      const take=Math.min(channel.length-index,head.length-this.offset);
      channel.set(head.subarray(this.offset,this.offset+take),index);
      this.available-=take;
      index+=take;
      this.offset+=take;
      if(this.offset===head.length){this.queue.shift();this.offset=0;}
    }
    if(!this.available&&this.finished){this.port.postMessage('ended');return false;}
    if(index<channel.length){this.buffering=true;this.port.postMessage('buffering');}
    return true;
  }
}
registerProcessor('speech-pcm',SpeechPCM);
