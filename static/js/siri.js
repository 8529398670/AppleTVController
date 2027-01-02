// Asking the TV's Siri for something, typed or spoken.
const Siri = {
	RATE: 16000,
	// The TV stops listening around here.
	maxMs: 15000,
	taping: null,
	starting: false,

	init() {
		Dom.onSubmit( Dom.get( "remote-siri-form" ) , () => this.type() );
		const mic = Dom.get( "remote-siri-mic" );
		mic.hidden = !( window.isSecureContext && navigator.mediaDevices && window.AudioWorkletNode );
		mic.addEventListener( "click" , () => ( this.taping ? this.finish() : this.listen() ) );
	},

	async type() {
		const input = Dom.get( "remote-siri-text" );
		const text = input.value.trim();
		if ( !text ) return;
		if ( await Remote.send( "siri" , { text: text } ) ) input.value = "";
	},

	paint() {
		const on = Boolean( this.taping );
		const mic = Dom.get( "remote-siri-mic" );
		const label = I18n.get( on ? "remote.siri_stop" : "remote.siri_talk" );
		mic.classList.toggle( "btn-danger" , on );
		mic.classList.toggle( "btn-outline-secondary" , !on );
		mic.setAttribute( "aria-pressed" , String( on ) );
		mic.setAttribute( "aria-label" , label );
		mic.title = label;
		Dom.show( Dom.get( "remote-siri-listening" ) , on );
	},

	async listen() {
		if ( this.starting ) return;
		this.starting = true;
		const tape = { id: Remote.chosen , pieces: [] };
		try {
			tape.stream = await navigator.mediaDevices.getUserMedia( { audio: { channelCount: 1 , echoCancellation: true , noiseSuppression: true } } );
			tape.context = new AudioContext( { sampleRate: this.RATE } );
			await tape.context.audioWorklet.addModule( "/js/mic_worklet.js" );
			const samples = new AudioWorkletNode( tape.context , "mic-samples" );
			samples.port.onmessage = ( event ) => tape.pieces.push( new Uint8Array( event.data ) );
			tape.context.createMediaStreamSource( tape.stream ).connect( samples );
			// Plays nothing: some browsers only run what leads to the speakers.
			samples.connect( tape.context.destination );
			tape.timer = window.setTimeout( () => this.finish() , this.maxMs );
			this.taping = tape;
		} catch ( error ) {
			this.close( tape );
			Dom.toast( I18n.get( "remote.siri_no_mic" ) , "error" );
		}
		this.starting = false;
		this.paint();
	},

	close( tape ) {
		window.clearTimeout( tape.timer );
		if ( tape.stream ) tape.stream.getTracks().forEach( ( track ) => track.stop() );
		if ( tape.context ) tape.context.close();
	},

	async finish() {
		const tape = this.taping;
		if ( !tape ) return;
		this.taping = null;
		this.close( tape );
		this.paint();
		const whole = new Blob( tape.pieces );
		const limit = this.RATE * 2 * this.maxMs / 1000;
		if ( !whole.size ) return;
		const url = await new Promise( ( done ) => {
			const reader = new FileReader();
			reader.onload = () => done( reader.result );
			reader.readAsDataURL( whole.slice( 0 , limit ) );
		});
		// To the TV it was said to, even when another is picked since.
		try { await Api.deviceDo( tape.id , "siri" , { sound: url.slice( url.indexOf( "," ) + 1 ) } ); }
		catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
	},
};
