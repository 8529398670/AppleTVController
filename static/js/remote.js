// The Remote screen: the chosen device, what it plays, and its buttons. All of
// it is in index.html and changed in place, so a TV that plays on never moves
// the buttons under a thumb.
const Remote = {
	storageKey: "remote-device",
	soundKey: "remote-link-sound",
	// How long a press has to last to hold the button on the TV.
	holdMs: 600,
	// What a press of fast forward goes through.
	SCAN_SPEEDS: [ 8 , 24 , 48 , 96 ],
	// How far a finger has to go across the pad to be a swipe.
	swipePx: 40,
	SLEEP_MINUTES: [ 15 , 30 , 45 , 60 , 90 , 120 ],
	chosen: null,
	// Presses go one after another, in the order they were made.
	queue: Promise.resolve(),
	waiting: 0,
	// Set while a slider is being moved, so news does not pull it back.
	seeking: false,
	sliding: false,
	typing: false,
	// The TV picked for links by hand.
	linkTo: null,
	appList: null,
	appsOf: null,

	async init() {
		this.chosen = localStorage.getItem( this.storageKey ) || House.me.default_device;
		Dom.get( "remote-device" ).addEventListener( "change" , ( event ) => this.choose( event.target.value ) );
		Dom.all( "#remote-panel [data-button]" ).forEach( ( button ) => this.wire( button ) );
		this.wirePad();
		this.wireSliders();
		this.wireText();
		this.wireApps();
		this.wireLink();
		NowPlaying.init();
		UpNext.init();
		SceneInfo.init();
		Dom.onPress( Dom.get( "remote-power" ) , () => {
			const device = this.device();
			return this.send( "power" , { on: !this.isOn( device ) } );
		});
		this.sleepMenu();
		this.loudMenu();
		this.appearanceMenu();
		this.noiseMenu();
		Siri.init();
		Dom.get( "remote-speakers" ).addEventListener( "show.bs.dropdown" , () => this.openSpeakers() );
		Dom.get( "remote-captions" ).addEventListener( "show.bs.dropdown" , () => this.openCaptions() );
		Dom.get( "remote-audio" ).addEventListener( "show.bs.dropdown" , () => this.openAudio() );
		Dom.onPress( Dom.get( "remote-rewind" ) , () => this.scan( -1 ) );
		Dom.onPress( Dom.get( "remote-forward" ) , () => this.scan( 1 ) );
		Dom.onPress( Dom.get( "remote-speed" ) , () => this.send( "scan" , { speed: 1 } ) );
		Changes.watch( "devices" , { screen: "remote" , refresh: () => this.refresh() } );
		Changes.watch( "scenes" , { screen: "remote" , refresh: () => Scenes.refresh() } );
		// The bar moves by itself between two pieces of news.
		window.setInterval( () => this.tick() , 1000 );
		this.paint();
	},

	showing() {
		return Dom.get( "remote-panel" ).classList.contains( "view-active" );
	},

	device() {
		return House.devices.find( ( each ) => each.id === this.chosen ) || null;
	},

	isOn( device ) {
		return device.power !== false;
	},

	can( what ) {
		const device = this.device();
		return Boolean( device ) && device.can.includes( what );
	},

	choose( id ) {
		this.chosen = id;
		this.linkTo = null;
		localStorage.setItem( this.storageKey , id );
		this.typing = false;
		this.closeApps();
		this.paint();
	},

	async refresh() {
		await House.load();
		this.paint();
	},

	// ---- what is sent ----

	// Everything but a button: answers whether it worked, and says why not.
	async send( what , body ) {
		try {
			await Api.deviceDo( this.chosen , what , body );
			return true;
		} catch ( error ) {
			Dom.toast( Dom.worded( error ) , "error" );
			return false;
		}
	},

	// Buttons are not busy while they are sent: three quick presses are three
	// presses. More than a few waiting means the TV stopped answering.
	press( button , action ) {
		if ( !this.can( button ) || this.waiting >= 8 ) return;
		const id = this.chosen;
		this.waiting += 1;
		this.queue = this.queue.then( async () => {
			try {
				await Api.deviceDo( id , "press" , { button: button , action: action || "tap" } );
			} catch ( error ) {
				Dom.toast( Dom.worded( error ) , "error" );
			} finally {
				this.waiting -= 1;
			}
		});
	},

	// A press, or a long one where the TV knows the difference.
	wire( button ) {
		const name = button.dataset.button;
		let timer = null;
		let held = false;
		const stop = () => window.clearTimeout( timer );
		if ( House.HOLDABLE.includes( name ) ) {
			button.addEventListener( "pointerdown" , ( event ) => {
				held = false;
				if ( event.button !== 0 ) return;
				timer = window.setTimeout( () => { held = true; this.press( name , "hold" ); } , this.holdMs );
			});
			[ "pointerup" , "pointerleave" , "pointercancel" ].forEach( ( kind ) => button.addEventListener( kind , stop ) );
			button.addEventListener( "contextmenu" , ( event ) => event.preventDefault() );
		}
		button.addEventListener( "click" , () => {
			if ( held || this.swiped ) {
				held = false;
				return;
			}
			this.press( name );
		});
	},

	// A swipe across the pad is that arrow.
	wirePad() {
		const pad = Dom.get( "remote-pad" );
		let from = null;
		pad.addEventListener( "pointerdown" , ( event ) => {
			this.swiped = false;
			from = { x: event.clientX , y: event.clientY };
		});
		window.addEventListener( "pointerup" , ( event ) => {
			if ( !from ) return;
			const [ x , y ] = [ event.clientX - from.x , event.clientY - from.y ];
			from = null;
			if ( Math.max( Math.abs( x ) , Math.abs( y ) ) < this.swipePx ) return;
			// The click that may follow is the end of the swipe, not a press.
			this.swiped = true;
			window.setTimeout( () => { this.swiped = false; } , 50 );
			this.press( Math.abs( x ) > Math.abs( y ) ? ( x > 0 ? "right" : "left" ) : ( y > 0 ? "down" : "up" ) );
		});
		window.addEventListener( "pointercancel" , () => { from = null; } );
	},

	wireSliders() {
		const volume = Dom.get( "remote-volume" );
		volume.addEventListener( "input" , () => {
			this.sliding = true;
			this.volumeText( Number( volume.value ) );
		});
		volume.addEventListener( "change" , async () => {
			const level = Number( volume.value );
			if ( await this.send( "volume" , { level: level } ) && this.device() ) this.device().volume = level;
			this.sliding = false;
			this.paintVolume();
		});
		const seek = Dom.get( "remote-seek" );
		seek.addEventListener( "input" , () => {
			this.seeking = true;
			Dom.text( Dom.get( "remote-position" ) , this.time( Number( seek.value ) ) );
		});
		seek.addEventListener( "change" , async () => {
			const position = Number( seek.value );
			const device = this.device();
			if ( await this.send( "seek" , { position: position } ) && device && device.playing ) {
				Object.assign( device.playing , { position: position , position_at: new Date().toISOString() } );
			}
			this.seeking = false;
			this.tick();
		});
	},

	// ---- the sleep timer ----

	sleepMenu() {
		const item = ( text , minutes ) => Dom.el( "li" , { children: [
			Dom.el( "button" , { class: "dropdown-item" , text: text , attrs: { type: "button" } , on: { click: () => this.sleep( minutes ) } } ) ] } );
		Dom.swap( Dom.get( "remote-sleep-menu" ) , ...this.SLEEP_MINUTES.map( ( minutes ) => item( House.fill( "remote.sleep_minutes" , { count: minutes } ) , minutes ) ),
			item( I18n.get( "remote.sleep_off" ) , 0 ) );
	},

	async sleep( minutes ) {
		try {
			const device = await Api.deviceDo( this.chosen , "sleep-timer" , { minutes: minutes } );
			await this.refresh();
			Dom.toast( device.sleep_at ? House.fill( "remote.sleep_set" , { device: device.name , time: House.clock( device.sleep_at ) } ) : I18n.get( "remote.sleep_cancelled" ) , "ok" );
		} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
	},

	// ---- captions ----

	// Asked each time: the TV does not say when it is changed there.
	async openCaptions() {
		const menu = Dom.get( "remote-captions-menu" );
		const id = this.chosen;
		const note = ( text ) => Dom.swap( menu , Dom.el( "li" , { class: "dropdown-item-text small" , text: text } ) );
		note( I18n.get( "remote.captions_loading" ) );
		try {
			const now = ( await Api.deviceCaptions( id ) ).setting;
			if ( id !== this.chosen ) return;
			Dom.swap( menu , ...[ "on" , "off" , "auto" ].map( ( setting ) => Dom.el( "li" , { children: [
				Dom.el( "button" , {
					class: "dropdown-item" + ( setting === now ? " active" : "" ) ,
					text: I18n.get( "remote.captions_" + setting ) ,
					attrs: { type: "button" , "aria-pressed": String( setting === now ) } ,
					on: { click: () => this.send( "captions" , { setting: setting } ) } ,
				} ) ] } ) ) );
		} catch ( error ) { note( Dom.worded( error ) ); }
	},

	// ---- the language it is heard in ----

	async openAudio() {
		const menu = Dom.get( "remote-audio-menu" );
		const id = this.chosen;
		const note = ( text ) => Dom.swap( menu , Dom.el( "li" , { class: "dropdown-item-text small" , text: text } ) );
		note( I18n.get( "remote.captions_loading" ) );
		try {
			const languages = ( await Api.deviceAudioLanguages( id ) ).languages;
			if ( id !== this.chosen ) return;
			if ( languages.length < 2 ) {
				note( I18n.get( "remote.audio_one" ) );
				return;
			}
			Dom.swap( menu , ...languages.map( ( each ) => Dom.el( "li" , { children: [
				Dom.el( "button" , {
					class: "dropdown-item" + ( each.on ? " active" : "" ) ,
					text: each.name ,
					attrs: { type: "button" , "aria-pressed": String( each.on ) } ,
					on: { click: () => this.send( "audio-language" , { id: each.id } ) } ,
				} ) ] } ) ) );
		} catch ( error ) { note( Dom.worded( error ) ); }
	},

	// ---- fast forward and rewind ----

	// Each press goes faster, up to the fastest. The other way starts anew.
	scan( way ) {
		const device = this.device();
		const now = ( device.playing ? device.playing.speed : 1 ) * way;
		const speed = now > 1 ? this.SCAN_SPEEDS.find( ( each ) => each > now ) || this.SCAN_SPEEDS.at( -1 ) : this.SCAN_SPEEDS[ 0 ];
		return this.send( "scan" , { speed: speed * way } );
	},

	paintScan( device ) {
		Dom.show( Dom.get( "remote-scan" ) , device.can.includes( "scan" ) && App.currentUser.role !== "viewer" );
		const speed = device.playing ? device.playing.speed : 1;
		Dom.text( Dom.get( "remote-speed" ) , speed === 1 ? I18n.get( "remote.speed_normal" ) : House.fill( speed < 0 ? "remote.speed_back" : "remote.speed_forward" , { speed: Math.abs( speed ) } ) );
		Dom.get( "remote-speed" ).disabled = speed === 1;
	},

	// ---- Reduce Loud Sounds ----

	// Neither is marked as on: the TV never says which one is.
	loudMenu() {
		Dom.swap( Dom.get( "remote-loud-menu" ) , ...[ "on" , "off" ].map( ( setting ) => Dom.el( "li" , { children: [
			Dom.el( "button" , { class: "dropdown-item" , text: I18n.get( "remote.loud_" + setting ) , attrs: { type: "button" } , on: { click: () => this.loud( setting ) } } ) ] } ) ) );
	},

	async loud( setting ) {
		if ( await this.send( "reduce-loud-sounds" , { on: setting === "on" } ) ) Dom.toast( House.fill( "remote.loud_sent" , { setting: I18n.get( "remote.loud_" + setting ) } ) , "ok" );
	},

	// ---- light and dark ----

	// Neither is marked as on: the TV never says which one is.
	appearanceMenu() {
		Dom.swap( Dom.get( "remote-appearance-menu" ) , ...[ "light" , "dark" ].map( ( mode ) => Dom.el( "li" , { children: [
			Dom.el( "button" , { class: "dropdown-item" , text: I18n.get( "remote.appearance_" + mode ) , attrs: { type: "button" } , on: { click: () => this.appearance( mode ) } } ) ] } ) ) );
	},

	async appearance( mode ) {
		if ( await this.send( "appearance" , { mode: mode } ) ) Dom.toast( House.fill( "remote.appearance_sent" , { mode: I18n.get( "remote.appearance_" + mode ) } ) , "ok" );
	},

	// ---- Enhance Dialogue ----

	// Prime Video calls it Dialogue Boost, and has names of its own.
	enhanceNames( device ) {
		return device.app && device.app.id === "com.amazon.aiv.AIVApp" ? "remote.boost" : "remote.enhance";
	},

	// None is marked as on here either.
	enhanceMenu( names ) {
		if ( this.enhanceNamed === names ) return;
		this.enhanceNamed = names;
		Dom.get( "remote-enhance-name" ).textContent = I18n.get( names );
		Dom.swap( Dom.get( "remote-enhance-menu" ) , ...[ "enhance_more" , "enhance" , "off" ].map( ( level ) => Dom.el( "li" , { children: [
			Dom.el( "button" , { class: "dropdown-item" , text: I18n.get( names + "_" + level ) , attrs: { type: "button" } , on: { click: () => this.enhance( level , names ) } } ) ] } ) ) );
	},

	// It takes a while: the server presses through the TV's menu.
	async enhance( level , names ) {
		const button = Dom.get( "remote-enhance-button" );
		button.disabled = true;
		Dom.toast( I18n.get( "remote.enhance_busy" ) , "ok" );
		if ( await this.send( "enhance-dialogue" , { level: level } ) ) Dom.toast( House.fill( names + "_sent" , { level: I18n.get( names + "_" + level ) } ) , "ok" );
		button.disabled = false;
	},

	// ---- AirPods noise control ----

	// None is marked as on: the TV never says which one is.
	noiseMenu() {
		Dom.swap( Dom.get( "remote-noise-menu" ) , ...[ "noise_cancellation" , "transparency" , "automatic" , "off" ].map( ( mode ) => Dom.el( "li" , { children: [
			Dom.el( "button" , { class: "dropdown-item" , text: I18n.get( "remote.noise_" + mode ) , attrs: { type: "button" } , on: { click: () => this.noise( mode ) } } ) ] } ) ) );
	},

	async noise( mode ) {
		if ( await this.send( "noise-control" , { mode: mode } ) ) Dom.toast( House.fill( "remote.noise_sent" , { mode: I18n.get( "remote.noise_" + mode ) } ) , "ok" );
	},

	// ---- what a TV plays through ----

	async openSpeakers() {
		const menu = Dom.get( "remote-speakers-menu" );
		const id = this.chosen;
		Dom.swap( menu , Dom.el( "div" , { class: "small text-body-secondary" , text: I18n.get( "remote.speakers_loading" ) } ) );
		try {
			this.paintSpeakers( id , ( await Api.deviceSpeakers( id ) ).speakers );
		} catch ( error ) { Dom.swap( menu , Dom.el( "div" , { class: "small" , text: Dom.worded( error ) } ) ); }
	},

	paintSpeakers( id , speakers ) {
		const boxes = [];
		const rows = speakers.map( ( speaker ) => {
			const box = Dom.el( "input" , { class: "form-check-input" , attrs: { type: "checkbox" , id: "speaker-" + speaker.id } } );
			box.checked = speaker.on;
			box.addEventListener( "change" , async () => {
				// Headphones play alone: ticking them clears the rest, and the other way around.
				const before = boxes.map( ( each ) => ( each.box === box ? !box.checked : each.box.checked ) );
				if ( box.checked ) boxes.forEach( ( each ) => { if ( each.box !== box && ( speaker.headphones || each.headphones ) ) each.box.checked = false; } );
				if ( speaker.headphones && !box.checked ) boxes.find( ( each ) => each.id === "self" ).box.checked = true;
				const wanted = boxes.filter( ( each ) => each.box.checked ).map( ( each ) => each.id );
				if ( !wanted.length ) { box.checked = true; return; }
				boxes.forEach( ( each ) => { each.box.disabled = true; } );
				if ( !await this.send( "speakers" , { speakers: wanted } ) ) boxes.forEach( ( each , index ) => { each.box.checked = before[ index ]; } );
				boxes.forEach( ( each ) => { each.box.disabled = false; } );
			});
			boxes.push( { id: speaker.id , box: box , headphones: speaker.headphones } );
			const name = speaker.id === "self" ? I18n.get( "remote.speakers_own" ) : speaker.name;
			return Dom.el( "div" , { class: "form-check text-nowrap" , children: [ box , Dom.el( "label" , { class: "form-check-label" , text: name , attrs: { for: box.id } } ) ] } );
		});
		Dom.swap( Dom.get( "remote-speakers-menu" ) , ...rows );
	},

	// ---- typing ----

	wireText() {
		const input = Dom.get( "remote-text" );
		Dom.typed( input , () => this.send( "text" , { text: input.value , mode: "set" } ) , 250 );
		// Enter is OK on the TV's keyboard: it moves on from the field.
		input.addEventListener( "keydown" , ( event ) => {
			if ( event.key === "Enter" && !event.isComposing ) this.press( "select" );
		});
		Dom.onPress( Dom.get( "remote-text-clear" ) , async () => {
			if ( await this.send( "text" , { mode: "clear" } ) ) input.value = "";
			input.focus( { preventScroll: true } );
		});
	},

	// The box appears with a text field on the TV, holding what is in it.
	async paintText( device ) {
		const open = device.typing && device.can.includes( "type" );
		Dom.show( Dom.get( "remote-text-card" ) , open );
		if ( open === this.typing ) return;
		this.typing = open;
		const input = Dom.get( "remote-text" );
		input.value = "";
		if ( !open ) return;
		try {
			const text = ( await Api.deviceText( device.id ) ).text;
			if ( input.value === "" && this.chosen === device.id ) input.value = text;
		} catch ( error ) { /* it can still be typed over */ }
	},

	// ---- apps ----

	wireApps() {
		const toggle = Dom.get( "remote-apps-toggle" );
		Dom.onPress( toggle , async () => {
			if ( !Dom.get( "remote-apps-all" ).hidden ) return this.closeApps();
			if ( !await this.loadApps( false ) ) return undefined;
			Dom.show( Dom.get( "remote-apps-all" ) , true );
			toggle.setAttribute( "aria-expanded" , "true" );
			return undefined;
		});
		Dom.onPress( Dom.get( "remote-apps-close" ) , async () => {
			if ( await this.send( "close-apps" , {} ) ) Dom.toast( I18n.get( "remote.apps_closed" ) , "ok" );
		});
		Dom.onPress( Dom.get( "remote-apps-refresh" ) , () => this.loadApps( true ) );
		Dom.get( "remote-apps-search" ).addEventListener( "input" , () => this.paintAppList() );
	},

	closeApps() {
		Dom.show( Dom.get( "remote-apps-all" ) , false );
		Dom.get( "remote-apps-toggle" ).setAttribute( "aria-expanded" , "false" );
	},

	async loadApps( again ) {
		const id = this.chosen;
		if ( !again && this.appsOf === id ) return true;
		try {
			const apps = ( await Api.deviceApps( id , again ) ).apps;
			apps.forEach( ( app ) => { House.apps[ app.id ] = app.name; } );
			this.appList = apps.sort( ( one , other ) => one.name.localeCompare( other.name ) );
			this.appsOf = id;
			this.paintAppList();
			return true;
		} catch ( error ) {
			Dom.toast( Dom.worded( error ) , "error" );
			return false;
		}
	},

	launchButton( app , look ) {
		return Dom.el( "button" , { class: look , text: app.name , attrs: { type: "button" , "data-key": look + app.id } , on: { click: () => this.send( "launch" , { app: app.id } ) } } );
	},

	paintAppList() {
		const device = this.device();
		if ( !device || this.appsOf !== device.id ) return;
		const wanted = Dom.get( "remote-apps-search" ).value.trim().toLowerCase();
		const pinned = device.favorites.map( ( app ) => app.id );
		const shown = this.appList.filter( ( app ) => app.name.toLowerCase().includes( wanted ) );
		const rows = shown.map( ( app ) => {
			const on = pinned.includes( app.id );
			const label = House.fill( on ? "remote.app_unpin" : "remote.app_pin" , { name: app.name } );
			return Dom.el( "div" , { class: "col" , children: [ Dom.el( "div" , { class: "d-flex gap-1" , children: [
				this.launchButton( app , "btn btn-outline-secondary flex-grow-1 flex-shrink-1 text-start text-truncate" ),
				Dom.el( "button" , { class: "btn app-icon-button" , attrs: { type: "button" , title: label , "aria-label": label , "aria-pressed": String( on ) , "data-key": "pin-" + app.id },
					children: [ House.icon( on ? "star-fill" : "star" ) ] , on: { click: () => this.pin( app.id , !on ) } } ),
			]})]});
		});
		if ( rows.length === 0 ) rows.push( Dom.el( "p" , { class: "text-body-secondary mb-0" , text: I18n.get( wanted ? "ui.no_matches" : "remote.apps_empty" ) } ) );
		Dom.swap( Dom.get( "remote-apps-list" ) , ...rows );
	},

	async pin( appId , on ) {
		const device = this.device();
		const before = device.favorites.map( ( app ) => app.id );
		const after = on ? before.concat( appId ) : before.filter( ( id ) => id !== appId );
		const set = async ( apps ) => {
			await Api.deviceDo( device.id , "favorites" , { apps: apps } );
			await this.refresh();
			this.paintAppList();
		};
		try {
			await Undo.run( { label: I18n.get( "undo.favorites" ) , do: () => set( after ) , undo: () => set( before ) } );
		} catch ( error ) { App.showError( error.message ); }
	},

	// ---- opening a link ----

	wireLink() {
		const input = Dom.get( "remote-link" );
		const button = Dom.get( "remote-link-open" );
		Dom.get( "remote-link-device" ).addEventListener( "change" , ( event ) => { this.linkTo = event.target.value; this.paintLinkDefault(); } );
		Dom.onPress( Dom.get( "remote-link-default" ) , async () => {
			const id = Dom.get( "remote-link-device" ).value;
			const wanted = House.me.default_device === id ? "" : id;
			try {
				await Api.setDefaultDevice( wanted );
				House.me.default_device = wanted;
				this.linkTo = null;
				this.paintLink();
				Dom.toast( wanted ? House.fill( "remote.link_default_set" , { device: House.deviceName( id ) } ) : I18n.get( "remote.link_default_off" ) , "ok" );
			} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
		});
		const sound = Dom.get( "remote-link-sound" );
		sound.addEventListener( "change" , () => localStorage.setItem( this.soundKey , sound.value ) );
		input.addEventListener( "input" , () => this.chooseLinkSound() );
		Dom.get( "remote-link-form" ).addEventListener( "submit" , ( event ) => {
			event.preventDefault();
			Dom.busy( button , async () => {
				const link = this.findLink( input.value );
				if ( !link ) { input.focus(); return; }
				const id = Dom.get( "remote-link-device" ).value;
				const channel = this.twitchChannel( link );
				const spotify = this.isSpotify( link );
				const tcm = this.isTcm( link );
				if ( tcm ) Dom.toast( House.fill( "remote.link_tcm" , { device: House.deviceName( id ) } ) , "ok" );
				if ( spotify ) Dom.toast( House.fill( "remote.link_spotify" , { device: House.deviceName( id ) } ) , "ok" );
				if ( channel ) Dom.toast( House.fill( "remote.link_twitch" , { channel: channel , device: House.deviceName( id ) } ) , "ok" );
				try {
					await Api.deviceDo( id , "launch" , { app: link , speakers: sound.value ? [ sound.value ] : [] , shuffle: Dom.get( "remote-link-shuffle" ).checked } );
					input.value = "";
					this.chooseLinkSound();
					if ( channel ) { Dom.toast( House.fill( "remote.link_twitch_done" , { channel: channel , device: House.deviceName( id ) } ) , "ok" ); return; }
					if ( spotify ) { Dom.toast( House.fill( "remote.link_spotify_done" , { device: House.deviceName( id ) } ) , "ok" ); return; }
					if ( tcm ) { Dom.toast( House.fill( "remote.link_tcm_done" , { device: House.deviceName( id ) } ) , "ok" ); return; }
					const words = { device: House.deviceName( id ) , speakers: sound.selectedOptions[ 0 ].textContent };
					Dom.toast( House.fill( sound.value ? "remote.link_sent_to" : "remote.link_sent" , words ) , "ok" );
				} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
			});
		});
	},

	// A share sheet often copies words around the link: only the link is sent.
	findLink( text ) {
		const found = text.match( /[a-z][a-z0-9+.-]*:\/\/\S+/i );
		return found ? found[ 0 ] : text.trim();
	},

	// Every TV that opens links. First choice: one picked just now, then this
	// person's default, then the newest.
	paintLink() {
		const tvs = House.devices.filter( ( device ) => device.status === "connected" && device.can.includes( "launch" ) );
		Dom.show( Dom.get( "remote-link-card" ) , tvs.length > 0 );
		if ( !tvs.length ) return;
		const picker = Dom.get( "remote-link-device" );
		const options = tvs.map( ( device ) => device.id + device.name ).join( "|" );
		if ( picker.dataset.options !== options ) {
			picker.dataset.options = options;
			Dom.swap( picker , ...tvs.map( ( device ) => Dom.el( "option" , { text: device.name , attrs: { value: device.id } } ) ) );
		}
		const wanted = [ this.linkTo , House.me.default_device ].find( ( id ) => tvs.some( ( device ) => device.id === id ) );
		picker.value = wanted || this.newest( tvs ).id;
		this.paintLinkDefault();
		this.paintLinkSound();
	},

	// By its model: AppleTV14,1 came after AppleTV6,2.
	newest( tvs ) {
		const made = ( device ) => ( device.model.match( /\d+/g ) || [] ).slice( 0 , 2 ).reduce( ( sum , part ) => sum * 1000 + Number( part ) , 0 );
		return tvs.reduce( ( best , device ) => ( made( device ) > made( best ) ? device : best ) );
	},

	paintLinkDefault() {
		const on = Dom.get( "remote-link-device" ).value === House.me.default_device;
		Dom.get( "remote-link-default" ).setAttribute( "aria-pressed" , String( on ) );
		Dom.get( "remote-link-default-icon" ).className = "bi " + ( on ? "bi-star-fill" : "bi-star" );
	},

	// Where a link's sound goes: every HomePod and TV unless this browser
	// keeps another choice (as it is, the HomePods alone, or one of them).
	paintLinkSound() {
		const picker = Dom.get( "remote-link-sound" );
		const others = Object.entries( House.speakerNames ).filter( ( [ id ] ) => id !== "self" );
		Dom.show( picker , others.length > 0 );
		const rows = [ [ "" , I18n.get( "remote.link_sound_same" ) ] ];
		if ( others.some( ( [ id ] ) => !House.headphoneIds.includes( id ) ) ) rows.push( [ "homepods" , I18n.get( "remote.link_sound_all" ) ] , [ "everywhere" , I18n.get( "remote.link_sound_everywhere" ) ] );
		rows.push( ...others );
		const options = rows.flat().join( "|" );
		if ( picker.dataset.options === options ) return;
		picker.dataset.options = options;
		Dom.swap( picker , ...rows.map( ( [ id , name ] ) => Dom.el( "option" , { text: name , attrs: { value: id } } ) ) );
		this.chooseLinkSound();
	},

	// A stream stays on its TV unless told otherwise, so music elsewhere goes on.
	chooseLinkSound() {
		const picker = Dom.get( "remote-link-sound" );
		const has = ( wanted ) => Array.from( picker.options ).some( ( option ) => option.value === wanted );
		const kept = localStorage.getItem( this.soundKey );
		const fallback = this.twitchChannel( Dom.get( "remote-link" ).value ) || !has( "everywhere" ) ? "" : "everywhere";
		picker.value = kept !== null && has( kept ) ? kept : fallback;
	},

	// For the words only: app/devices/twitch.py decides what is a channel.
	twitchChannel( link ) {
		const found = /(?:^|[/.\s])twitch\.tv\/(\w{2,25})\/?(?:[?#\s]|$)/i.exec( link );
		return found ? found[ 1 ] : "";
	},

	// For the words only, like twitchChannel: app/devices/spotify.py decides.
	isSpotify( link ) {
		return /(?:^spotify:|(?:open|play)\.spotify\.com\/).*(?:album|artist|episode|playlist|show|track)[:/]\w{22}/i.test( link );
	},

	// For the words only too: app/devices/tcm.py decides.
	isTcm( link ) {
		return /^https?:\/\/(?:www\.)?tcm\.com\/watchtcm\/titles\/\d+\/?(?:[?#]|$)/i.test( link );
	},

	// ---- what it shows ----

	paint() {
		const any = House.devices.length > 0;
		Dom.show( Dom.get( "remote-none" ) , !any );
		Dom.show( Dom.get( "remote-none-add" ) , House.canEdit() );
		Dom.show( Dom.get( "remote-body" ) , any );
		if ( !any ) return;
		if ( !this.device() ) this.chosen = ( House.devices.find( ( each ) => each.kind === "apple_tv" ) || House.devices[ 0 ] ).id;
		NowPlaying.sync();
		const device = this.device();
		this.paintPicker();
		this.paintProblem( device );
		const connected = device.status === "connected";
		const tv = device.kind === "apple_tv";

		const power = Dom.get( "remote-power" );
		const on = this.isOn( device );
		Dom.show( power , tv );
		power.disabled = !connected || !( device.can.includes( on ? "turn_off" : "turn_on" ) );
		Dom.text( Dom.get( "remote-power-text" ) , I18n.get( on ? "remote.turn_off" : "remote.turn_on" ) );
		Dom.show( Dom.get( "remote-sleep" ).parentElement , tv );
		Dom.text( Dom.get( "remote-sleep-text" ) , device.sleep_at ? House.fill( "remote.sleep_at" , { time: House.clock( device.sleep_at ) } ) : I18n.get( "remote.sleep" ) );
		Dom.show( Dom.get( "remote-appearance" ) , tv && device.can.includes( "appearance" ) && App.currentUser.role !== "viewer" );
		const headphones = Dom.get( "remote-headphones" );
		Dom.show( headphones , device.headphones.length > 0 );
		Dom.text( headphones.querySelector( "span" ) , device.headphones.join( ", " ) );

		Dom.show( Dom.get( "remote-pad-column" ) , tv );
		Dom.all( "#remote-panel [data-button]" ).forEach( ( button ) => { button.disabled = !connected || !device.can.includes( button.dataset.button ); } );

		this.paintPlaying( device );
		this.paintVolume();
		this.paintText( device );
		this.paintScenes();
		this.paintApps( device , tv );
		this.paintLink();
		UpNext.paint( device );
		SceneInfo.paint( device );
	},

	paintPicker() {
		const picker = Dom.get( "remote-device" );
		const options = House.devices.map( ( device ) => device.id + device.name ).join( "|" );
		// Rebuilding it would close it under someone choosing.
		if ( picker.dataset.options !== options ) {
			picker.dataset.options = options;
			Dom.swap( picker , ...House.devices.map( ( device ) => Dom.el( "option" , { text: device.name , attrs: { value: device.id } } ) ) );
		}
		picker.value = this.chosen;
	},

	paintProblem( device ) {
		const box = Dom.get( "remote-problem" );
		Dom.show( box , device.status !== "connected" );
		if ( device.status === "connected" ) return;
		Dom.text( Dom.get( "remote-problem-text" ) , House.fill( "remote." + device.status , { device: device.name } ) );
		Dom.show( Dom.get( "remote-problem-pair" ) , device.status === "unpaired" && House.canEdit() );
	},

	// "Show · S2 E5", or "Artist · Album". Also the History screen's.
	subtitle( playing ) {
		if ( playing.series && playing.season && playing.episode ) return House.fill( "remote.episode" , { series: playing.series , season: playing.season , episode: playing.episode } );
		return [ playing.series , playing.artist , playing.album ].filter( ( each ) => each && each !== playing.title ).join( " · " );
	},

	paintPlaying( device ) {
		const playing = device.playing && device.playing.state !== "idle" ? device.playing : null;
		const connected = device.status === "connected";
		const state = !connected ? "" : !this.isOn( device ) ? "remote.state_off" : playing ? "remote.state_" + playing.state : "remote.state_idle";
		const app = device.app ? device.app.name : "";
		const words = state ? I18n.get( state ) : "";
		Dom.text( Dom.get( "remote-state" ) , words && app && this.isOn( device ) ? House.fill( "remote.state_app" , { state: words , app: app } ) : words );
		Dom.text( Dom.get( "remote-title" ) , ( playing && playing.title ) || app || device.name );
		Dom.text( Dom.get( "remote-subtitle" ) , playing ? this.subtitle( playing ) : "" );
		Dom.get( "remote-play-icon" ).className = "bi " + ( playing && playing.state === "playing" ? "bi-pause-fill" : "bi-play-fill" );
		Dom.get( "remote-art-icon" ).className = "bi bi-" + ( device.kind === "homepod" ? "speaker" : "tv" );
		// Only when that is not the app named above.
		const front = connected && device.front && !( playing && device.app && device.app.id === device.front.id ) ? device.front.name : "";
		Dom.show( Dom.get( "remote-front" ) , Boolean( front ) );
		Dom.text( Dom.get( "remote-front" ) , front ? House.fill( "remote.front" , { app: front } ) : "" );
		this.paintScan( device );
		this.paintArt( device , playing );
		this.tick();
	},

	// The picture stays until the next one is here. One that cannot be had
	// leaves the icon.
	paintArt( device , playing ) {
		const image = Dom.get( "remote-art" );
		const path = playing && playing.artwork_id ? Api.artworkPath( device.id , playing.artwork_id ) : "";
		if ( image.dataset.path === path ) return;
		image.dataset.path = path;
		Dom.show( image , false );
		if ( !path ) {
			image.removeAttribute( "src" );
			return;
		}
		image.onload = () => Dom.show( image , image.dataset.path === path );
		image.onerror = () => Dom.show( image , false );
		image.src = path;
	},

	time( seconds ) {
		const whole = Math.max( 0 , Math.floor( seconds ) );
		const [ hours , minutes , rest ] = [ Math.floor( whole / 3600 ) , Math.floor( whole / 60 ) % 60 , whole % 60 ];
		const two = ( number ) => String( number ).padStart( 2 , "0" );
		return hours ? hours + ":" + two( minutes ) + ":" + two( rest ) : minutes + ":" + two( rest );
	},

	// Where it is now: where it was, and the time since while it plays.
	position( playing ) {
		const since = playing.state === "playing" && playing.position_at ? ( Date.now() - new Date( playing.position_at ).getTime() ) / 1000 : 0;
		return Math.min( playing.total || Infinity , Math.max( 0 , playing.position + Math.max( 0 , since ) * ( playing.speed || 1 ) ) );
	},

	tick() {
		if ( !this.showing() ) return;
		NowPlaying.tick();
		SceneInfo.tick();
		if ( this.seeking ) return;
		const device = this.device();
		const playing = device && device.playing;
		const known = Boolean( playing ) && playing.state !== "idle" && playing.position !== null && playing.total > 0;
		Dom.get( "remote-time" ).classList.toggle( "invisible" , !known );
		if ( !known ) return;
		const seek = Dom.get( "remote-seek" );
		const now = this.position( playing );
		seek.max = Math.floor( playing.total );
		seek.value = Math.floor( now );
		seek.disabled = !device.can.includes( "seek" ) || App.currentUser.role === "viewer";
		seek.setAttribute( "aria-valuetext" , this.time( now ) );
		Dom.text( Dom.get( "remote-position" ) , this.time( now ) );
		Dom.text( Dom.get( "remote-total" ) , this.time( playing.total ) );
	},

	volumeText( level ) {
		Dom.text( Dom.get( "remote-volume-text" ) , level === null ? "–" : Math.round( level ) + "%" );
	},

	paintVolume() {
		const device = this.device();
		if ( !device || this.sliding ) return;
		const volume = Dom.get( "remote-volume" );
		const exact = device.can.includes( "set_volume" );
		Dom.show( Dom.get( "remote-captions" ) , device.kind === "apple_tv" && device.can.includes( "captions" ) && App.currentUser.role !== "viewer" );
		Dom.show( Dom.get( "remote-audio" ) , device.kind === "apple_tv" && device.can.includes( "audio_language" ) && App.currentUser.role !== "viewer" );
		Dom.show( Dom.get( "remote-siri-card" ) , device.kind === "apple_tv" && device.can.includes( "siri" ) && App.currentUser.role !== "viewer" );
		Dom.show( Dom.get( "remote-loud" ) , device.kind === "apple_tv" && device.can.includes( "reduce_loud_sounds" ) && App.currentUser.role !== "viewer" );
		this.enhanceMenu( this.enhanceNames( device ) );
		Dom.show( Dom.get( "remote-enhance" ) , device.kind === "apple_tv" && device.can.includes( "enhance_dialogue" ) && App.currentUser.role !== "viewer" );
		Dom.show( Dom.get( "remote-noise" ) , device.kind === "apple_tv" && device.can.includes( "noise_control" ) && App.currentUser.role !== "viewer" );
		Dom.show( Dom.get( "remote-speakers" ) , device.kind === "apple_tv" && device.can.includes( "speakers" ) && App.currentUser.role !== "viewer" );
		volume.disabled = !exact || App.currentUser.role === "viewer";
		volume.value = device.volume === null ? 0 : device.volume;
		this.volumeText( device.volume );
		Dom.show( Dom.get( "remote-volume-note" ) , device.status === "connected" && device.kind === "apple_tv" && !exact );
	},

	paintScenes() {
		const holder = Dom.get( "remote-scenes" );
		const drawn = JSON.stringify( House.scenes.map( ( scene ) => [ scene.id , scene.name , scene.icon , scene.device_id ] ) );
		Dom.show( Dom.get( "remote-scenes-card" ) , House.scenes.length > 0 );
		// Not while nothing changed: one of them may be running, and say so.
		if ( holder.dataset.drawn === drawn ) return;
		holder.dataset.drawn = drawn;
		Dom.swap( holder , ...House.scenes.map( ( scene ) => Scenes.runButton( scene , "btn btn-outline-secondary" ) ) );
	},

	paintApps( device , tv ) {
		const paired = device.paired.includes( "companion" );
		const note = Dom.get( "remote-apps-note" );
		Dom.show( Dom.get( "remote-apps-card" ) , tv && device.status !== "unpaired" );
		Dom.show( Dom.get( "remote-apps-tools" ) , paired );
		Dom.show( Dom.get( "remote-apps-close" ) , device.can.includes( "close_apps" ) );
		Dom.text( note , I18n.get( paired ? "remote.apps_none_pinned" : "remote.apps_unpaired" ) );
		Dom.show( note , !paired || device.favorites.length === 0 );
		const holder = Dom.get( "remote-favorites" );
		const drawn = JSON.stringify( [ device.id , device.favorites ] );
		if ( holder.dataset.drawn === drawn ) return;
		holder.dataset.drawn = drawn;
		Dom.swap( holder , ...device.favorites.map( ( app ) => this.launchButton( app , "btn btn-outline-secondary" ) ) );
	},
};

// The computer's keys, on the Remote screen only. Enter and space on a button
// that has the focus stay that button's.
[
	[ "up" , "ArrowUp" ] , [ "down" , "ArrowDown" ] , [ "left" , "ArrowLeft" ] , [ "right" , "ArrowRight" ] , [ "select" , "Enter" ] , [ "menu" , "Backspace" ],
	[ "home" , "H" ] , [ "play_pause" , "Space" ] , [ "volume_up" , "]" ] , [ "volume_down" , "[" ] , [ "mute" , "M" ],
].forEach( ( [ button , key ] ) => Shortcuts.register( { id: "remote_" + button , label: "keys." + button , keys: [ key ] , run: ( event ) => {
	if ( !Remote.device() || !Remote.showing() || App.currentUser.role === "viewer" ) return false;
	const focused = event.target.closest ? event.target.closest( "a, button, select, summary, input" ) : null;
	if ( focused && ( focused.matches( "select, input" ) || key === "Enter" || key === "Space" ) ) return false;
	if ( document.querySelector( ".dropdown-menu.show" ) ) return false;
	Remote.press( button );
	return undefined;
}}));
