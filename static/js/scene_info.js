// The In this scene card on the Remote screen: who is on the TV right now and
// which song plays, and every song of the title. The TV gives all of it at
// once, so it is asked for once a title and follows the time from there.
const SceneInfo = {
	// The TV and the title it is from.
	of: "",
	asking: "",
	found: null,
	drawn: "",

	init() {
		Dom.get( "scene-songs" ).addEventListener( "toggle" , () => this.songs() );
		window.addEventListener( "nav" , ( event ) => {
			if ( event.detail.screen === "remote" && Remote.device() ) this.paint( Remote.device() );
		});
	},

	key( device ) {
		return device.id + " " + ( device.scene || "" );
	},

	// Called by Remote.paint, so with every piece of news.
	paint( device ) {
		const able = device.status === "connected" && Boolean( device.scene );
		if ( !able ) this.of = this.asking = "";
		if ( !able || this.key( device ) !== this.of ) Object.assign( this , { found: null , drawn: "" } );
		if ( able && Remote.showing() && !this.found && this.asking !== this.key( device ) ) this.load( device );
		this.tick();
	},

	async load( device ) {
		const asked = this.asking = this.key( device );
		try {
			const found = await Api.deviceScene( device.id );
			if ( this.asking !== asked ) return;
			Object.assign( this , { found: found , of: asked , drawn: "" } );
			this.songs();
			this.tick();
		} catch {
			// The next piece of news asks again.
			if ( this.asking === asked ) this.asking = "";
		}
	},

	// Called every second while the Remote screen shows.
	tick() {
		const device = Remote.device();
		const playing = device && device.playing;
		const show = Boolean( this.found ) && Boolean( playing ) && playing.state !== "idle" && playing.position !== null;
		Dom.show( Dom.get( "scene-card" ) , show );
		if ( !show ) return;
		const now = Remote.position( playing );
		const here = ( each ) => each.times.some( ( [ start , end ] ) => start <= now && now < end );
		const songs = this.found.songs.filter( here );
		const people = this.found.people.filter( here );
		const drawn = this.of + JSON.stringify( [ songs , people ].map( ( rows ) => rows.map( ( each ) => each.id ) ) );
		if ( drawn === this.drawn ) return;
		this.drawn = drawn;
		Dom.swap( Dom.get( "scene-list" ) , ...songs.map( ( each ) => this.row( each , "music-note-beamed" , "song" ) ) , ...people.map( ( each ) => this.row( each , "person" , "person" ) ) );
		Dom.show( Dom.get( "scene-note" ) , !songs.length && !people.length );
		Dom.show( Dom.get( "scene-songs" ) , this.found.songs.length > 0 );
	},

	row( each , icon , kind ) {
		const art = Dom.el( "span" , { class: "scene-art scene-" + kind , children: [ Dom.el( "i" , { class: "bi bi-" + icon , attrs: { "aria-hidden": "true" } } ) ] } );
		if ( each.picture ) {
			const image = Dom.el( "img" , { attrs: { alt: "" , loading: "lazy" , src: Api.upNextPicturePath( this.of.split( " " )[ 0 ] , each.id ) } } );
			image.addEventListener( "error" , () => Dom.show( image , false ) );
			art.append( image );
		}
		return Dom.el( "li" , { class: "col" , children: [ Dom.el( "div" , { class: "scene-row" , children: [ art , this.words( each ) ] } ) ] } );
	},

	words( each ) {
		const name = each.link
			? Dom.el( "a" , { text: each.name , attrs: { href: each.link , target: "_blank" , rel: "noopener noreferrer" } } )
			: Dom.el( "span" , { text: each.name } );
		return Dom.el( "span" , { class: "up-next-words" , children: [ name , Dom.el( "span" , { class: "small text-body-secondary" , text: each.detail } ) ] } );
	},

	// Each with the time it starts, which is a button that goes there.
	songs() {
		if ( !this.found || !Dom.get( "scene-songs" ).open ) return;
		const can = Remote.device().can.includes( "seek" ) && App.currentUser.role !== "viewer";
		Dom.swap( Dom.get( "scene-songs-list" ) , ...this.found.songs.map( ( each ) => {
			const at = Remote.time( each.times[ 0 ][ 0 ] );
			const go = Dom.el( "button" , { class: "btn btn-sm btn-outline-secondary scene-time" , text: at , attrs: { type: "button" , "aria-label": House.fill( "scene.go" , { time: at , song: each.name } ) } } );
			go.disabled = !can;
			Dom.onPress( go , () => Remote.send( "seek" , { position: Math.floor( each.times[ 0 ][ 0 ] ) } ) );
			return Dom.el( "li" , { class: "scene-row" , children: [ go , this.words( each ) ] } );
		}));
	},
};
