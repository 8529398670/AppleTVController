// Hands the microphone's samples to the page, as 16-bit numbers.
class MicSamples extends AudioWorkletProcessor {
	process( inputs ) {
		const heard = inputs[ 0 ][ 0 ];
		if ( heard ) {
			const out = new Int16Array( heard.length );
			heard.forEach( ( value , at ) => { out[ at ] = Math.max( -1 , Math.min( 1 , value ) ) * 32767; } );
			this.port.postMessage( out.buffer , [ out.buffer ] );
		}
		return true;
	}
}
registerProcessor( "mic-samples" , MicSamples );
