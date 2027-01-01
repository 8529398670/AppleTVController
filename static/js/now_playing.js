// The Now playing card on the Remote screen: everything that plays anywhere in
// the house. A TV and the speakers playing along with it are one row. Pressing
// a row points the remote at it, and the remote follows by itself: when the
// screen is opened, and when something starts while nobody is using it.
const NowPlaying = {
	// How long the remote has to be left alone before it may follow.
	quietMs: 60 * 1000,
	touched: 0,
	// What played the last time, to know what has just started.
	before: null,
	rows: new Map(),

	init() {
		const touch = () => { this.touched = Date.now(); };
		[ "pointerdown" , "keydown" , "input" ].forEach( ( kind ) => Dom.get( "remote-panel" ).addEventListener( kind , touch ) );
		window.addEventListener( "nav" , ( event ) => {
			if ( event.detail.screen === "remote" && this.quiet() && this.follow( this.groups() ) ) Remote.paint();
		});
	},

	quiet() {
		return Date.now() - this.touched > this.quietMs;
	},

	state( device ) {
		if ( device.status !== "connected" || device.power === false || !device.playing ) return "idle";
		return device.playing.state;
	},

	// One entry for each thing that is on: the device to control first, then
	// those playing the same with it. What plays comes before what is paused.
	groups() {
		const found = [];
		const active = House.devices.filter( ( device ) => this.state( device ) !== "idle" );
		active.sort( ( one , other ) => ( other.kind === "apple_tv" ) - ( one.kind === "apple_tv" ) );
		active.forEach( ( device ) => {
			const same = device.group && found.find( ( each ) => each.device.group === device.group && ( !device.playing.title || each.device.playing.title === device.playing.title ) );
			if ( same ) same.others.push( device );
			else found.push( { device: device , others: [] } );
		});
		return found.sort( ( one , other ) => ( this.state( other.device ) === "playing" ) - ( this.state( one.device ) === "playing" ) );
	},

	has( group , id ) {
		return group.device.id === id || group.others.some( ( each ) => each.id === id );
	},

	// Points the remote at what plays, unless it already is. Answers whether it
	// moved. The choice is not stored: only one made by hand is.
	follow( groups ) {
		const playing = groups.filter( ( group ) => this.state( group.device ) === "playing" );
		if ( !playing.length || Remote.typing || playing.some( ( group ) => this.has( group , Remote.chosen ) ) ) return false;
		Remote.chosen = playing[ 0 ].device.id;
		Remote.closeApps();
		return true;
	},

	// Called by Remote.paint before it draws the chosen device.
	sync() {
		const groups = this.groups();
		const now = groups.filter( ( group ) => this.state( group.device ) === "playing" ).map( ( group ) => group.device.id );
		const started = this.before === null || now.some( ( id ) => !this.before.includes( id ) );
		this.before = now;
		if ( started && this.quiet() ) this.follow( groups );
		this.paint( groups );
	},

	paint( groups ) {
		const ids = groups.map( ( group ) => group.device.id );
		[ ...this.rows.keys() ].forEach( ( id ) => { if ( !ids.includes( id ) ) this.rows.delete( id ); } );
		groups.forEach( ( group ) => {
			if ( !this.rows.has( group.device.id ) ) this.rows.set( group.device.id , this.build( group.device.id ) );
			this.fill( this.rows.get( group.device.id ) , group );
		});
		Dom.show( Dom.get( "now-playing-none" ) , groups.length === 0 );
		const list = Dom.get( "now-playing-list" );
		const wanted = ids.map( ( id ) => this.rows.get( id ).element );
		// Only when the rows differ: putting them back in would drop the focus.
		if ( wanted.length !== list.children.length || wanted.some( ( each , index ) => list.children[ index ] !== each ) ) Dom.swap( list , ...wanted );
		this.tick();
	},

	build( id ) {
		const row = {
			art: Dom.el( "img" , { attrs: { alt: "" } } ),
			icon: Dom.el( "i" , { attrs: { "aria-hidden": "true" } } ),
			title: Dom.el( "span" , { class: "now-playing-title" } ),
			detail: Dom.el( "span" , { class: "now-playing-detail small text-body-secondary" } ),
			source: Dom.el( "span" , { class: "now-playing-detail small" } ),
			where: Dom.el( "span" , { class: "now-playing-detail small text-body-secondary" } ),
			bar: Dom.el( "span" , { class: "now-playing-bar" } ),
			toggleIcon: Dom.el( "i" , { attrs: { "aria-hidden": "true" } } ),
		};
		row.art.hidden = true;
		row.art.addEventListener( "load" , () => Dom.show( row.art , true ) );
		row.art.addEventListener( "error" , () => Dom.show( row.art , false ) );
		row.choose = Dom.el( "button" , { class: "now-playing-choose" , attrs: { type: "button" } , on: { click: () => Remote.choose( id ) } , children: [
			Dom.el( "span" , { class: "now-playing-art" , children: [ row.icon , row.art ] } ),
			Dom.el( "span" , { class: "now-playing-words" , children: [ row.title , row.detail , row.source , row.where ] } ),
		]});
		row.toggle = Dom.el( "button" , { class: "btn btn-outline-secondary" , attrs: { type: "button" , "data-write": "" } , children: [ row.toggleIcon ] } );
		Dom.onPress( row.toggle , async () => {
			try {
				await Api.deviceDo( id , "press" , { button: "play_pause" , action: "tap" } );
			} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
		});
		row.queue = Dom.el( "ol" , { class: "now-playing-queue small mb-0" , attrs: { id: "now-playing-queue-" + id } } );
		row.queue.hidden = true;
		row.more = Dom.el( "button" , { class: "btn btn-outline-secondary" , attrs: { type: "button" , "aria-expanded": "false" , "aria-controls": row.queue.id , "aria-label": I18n.get( "now_playing.up_next" ) , title: I18n.get( "now_playing.up_next" ) } , children: [
			Dom.el( "i" , { class: "bi bi-music-note-list" , attrs: { "aria-hidden": "true" } } ),
		]});
		row.shuffle = Dom.el( "button" , { class: "btn btn-outline-secondary" , attrs: { type: "button" , "data-write": "" , "aria-label": I18n.get( "now_playing.shuffle" ) , title: I18n.get( "now_playing.shuffle" ) } , children: [
			Dom.el( "i" , { class: "bi bi-shuffle" , attrs: { "aria-hidden": "true" } } ),
		]});
		Dom.onPress( row.shuffle , async () => {
			try {
				await Api.deviceDo( id , "shuffle" , { on: !row.device.playing.shuffle } );
			} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
		});
		row.more.addEventListener( "click" , () => this.openQueue( row , row.queue.hidden ) );
		row.element = Dom.el( "li" , { class: "now-playing-row app-nested" , attrs: { "data-key": "now-playing-" + id } , children: [ row.choose , row.more , row.shuffle , row.toggle , row.queue , row.bar ] } );
		return row;
	},

	fill( row , group ) {
		const device = group.device;
		const playing = device.playing;
		const on = playing.state === "playing";
		const names = [ device ].concat( group.others ).map( ( each ) => each.name ).join( " + " );
		const app = device.app ? device.app.name : "";
		row.device = device;
		Dom.text( row.title , playing.title || app || device.name );
		Dom.text( row.detail , Remote.subtitle( playing ) );
		Dom.text( row.source , this.source( playing ) );
		Dom.show( row.shuffle , device.can.includes( "shuffle" ) && ( playing.shuffle || playing.queue_total > 1 ) && App.currentUser.role !== "viewer" );
		row.shuffle.classList.toggle( "active" , playing.shuffle );
		row.shuffle.setAttribute( "aria-pressed" , String( playing.shuffle ) );
		const more = playing.queue_total !== null && playing.queue_index + 1 < playing.queue_total && device.kind === "apple_tv";
		Dom.show( row.more , more );
		if ( !more ) this.openQueue( row , false );
		// The next song is no longer next.
		else if ( !row.queue.hidden && row.queueFor !== this.song( playing ) ) this.openQueue( row , true );
		Dom.text( row.where , [ names , app , on ? "" : I18n.get( "remote.state_paused" ) ].filter( Boolean ).join( " · " ) );
		row.icon.className = "bi bi-" + ( device.kind === "homepod" ? "speaker" : "tv" );
		row.toggleIcon.className = "bi " + ( on ? "bi-pause-fill" : "bi-play-fill" );
		row.toggle.disabled = !device.can.includes( "play_pause" );
		row.toggle.setAttribute( "aria-label" , House.fill( on ? "now_playing.pause" : "now_playing.play" , { device: names } ) );
		const chosen = this.has( group , Remote.chosen );
		row.element.classList.toggle( "now-playing-chosen" , chosen );
		row.choose.setAttribute( "aria-pressed" , String( chosen ) );
		const path = playing.artwork_id ? Api.artworkPath( device.id , playing.artwork_id ) : "";
		if ( ( row.art.dataset.path || "" ) === path ) return;
		row.art.dataset.path = path;
		Dom.show( row.art , false );
		if ( path ) row.art.src = path;
		else row.art.removeAttribute( "src" );
	},

	// "Playlist: Summer · 3 of 134 · Shuffled": what it is played from. An
	// album's name is already in the line above.
	source( playing ) {
		const named = playing.collection && playing.collection !== playing.album;
		const words = [ named ? House.fill( "now_playing.from_" + ( playing.collection_kind || "other" ) , { name: playing.collection } ) : "" ];
		if ( playing.queue_total > 1 ) words.push( House.fill( "now_playing.place" , { number: playing.queue_index + 1 , total: playing.queue_total } ) );
		if ( playing.shuffle ) words.push( I18n.get( "now_playing.shuffled" ) );
		if ( playing.repeat ) words.push( I18n.get( "now_playing.repeat_" + playing.repeat ) );
		return words.filter( Boolean ).join( " · " );
	},

	song( playing ) {
		return [ playing.queue_index , playing.title , playing.artist , playing.collection , playing.shuffle ].join( "|" );
	},

	async openQueue( row , open ) {
		Dom.show( row.queue , open );
		row.more.setAttribute( "aria-expanded" , String( open ) );
		if ( !open ) {
			row.queueFor = "";
			return;
		}
		const wanted = row.queueFor = this.song( row.device.playing );
		const say = ( words ) => Dom.swap( row.queue , Dom.el( "li" , { class: "list-unstyled text-body-secondary" , text: words } ) );
		if ( !row.queue.children.length ) say( I18n.get( "now_playing.queue_loading" ) );
		try {
			const found = ( await Api.deviceQueue( row.device.id ) ).queue;
			if ( row.queueFor !== wanted ) return;
			if ( !found.length ) {
				say( I18n.get( "now_playing.queue_none" ) );
				return;
			}
			Dom.swap( row.queue , ...found.map( ( each ) => Dom.el( "li" , { children: [
				Dom.el( "span" , { text: each.title } ),
				Dom.el( "span" , { class: "text-body-secondary" , text: each.artist ? " · " + each.artist : "" } ),
			]}) ) );
		} catch ( error ) { if ( row.queueFor === wanted ) say( Dom.worded( error ) ); }
	},

	// The bars move by themselves between two pieces of news.
	tick() {
		this.rows.forEach( ( row ) => {
			const playing = row.device.playing;
			const known = playing.position !== null && playing.total > 0;
			row.bar.style.width = known ? Math.min( 100 , 100 * Remote.position( playing ) / playing.total ) + "%" : "0";
		});
	},
};
