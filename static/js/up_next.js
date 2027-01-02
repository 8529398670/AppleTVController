// The Up Next card on the Remote screen: the list of the Apple TV app on the
// chosen TV, each with a button that plays it there.
const UpNext = {
	// How many are shown before "Show more", and again with each press.
	step: 6,
	// A list this old is asked for again when the screen is looked at.
	oldMs: 10 * 60 * 1000,
	// The TV the list is from, and when it was asked.
	of: null,
	at: 0,
	items: [],
	shown: 0,
	after: "",

	init() {
		Dom.onPress( Dom.get( "up-next-refresh" ) , () => this.load( Remote.device() ) );
		Dom.onPress( Dom.get( "up-next-more" ) , () => this.more() );
		window.addEventListener( "nav" , ( event ) => {
			if ( event.detail.screen === "remote" && Remote.device() ) this.paint( Remote.device() );
		});
	},

	// Called by Remote.paint, so with every piece of news: it asks the TV only
	// for another TV or an old list that nobody has opened further.
	paint( device ) {
		const able = device.status === "connected" && device.can.includes( "up_next" );
		// A TV that is briefly away keeps the list it gave.
		Dom.show( Dom.get( "up-next-card" ) , able || ( this.of === device.id && this.items.length > 0 && device.status !== "unpaired" ) );
		if ( !able || !Remote.showing() ) return;
		if ( this.of !== device.id || ( Date.now() - this.at > this.oldMs && this.shown <= this.step ) ) this.load( device );
	},

	note( text ) {
		const note = Dom.get( "up-next-note" );
		Dom.text( note , text );
		Dom.show( note , Boolean( text ) );
	},

	async load( device ) {
		if ( !device ) return;
		const asked = this.at = Date.now();
		if ( this.of !== device.id ) {
			Object.assign( this , { of: device.id , items: [] , shown: 0 , after: "" } );
			this.draw();
			this.note( I18n.get( "up_next.loading" ) );
		}
		try {
			const page = await Api.deviceUpNext( device.id , "" );
			if ( this.of !== device.id || this.at !== asked ) return;
			Object.assign( this , { items: page.items , shown: this.step , after: page.after } );
			this.note( page.items.length ? "" : I18n.get( "up_next.empty" ) );
			this.draw();
		} catch ( error ) {
			if ( this.of === device.id && this.at === asked ) this.note( Dom.worded( error ) );
		}
	},

	async more() {
		const [ id , asked ] = [ this.of , this.at ];
		if ( this.shown + this.step > this.items.length && this.after ) {
			try {
				const page = await Api.deviceUpNext( id , this.after );
				if ( this.of !== id || this.at !== asked ) return;
				const known = new Set( this.items.map( ( each ) => each.id ) );
				this.items.push( ...page.items.filter( ( each ) => !known.has( each.id ) ) );
				this.after = page.after;
			} catch ( error ) {
				Dom.toast( Dom.worded( error ) , "error" );
				return;
			}
		}
		this.shown = Math.min( this.shown + this.step , this.items.length );
		this.draw();
	},

	draw() {
		Dom.swap( Dom.get( "up-next-list" ) , ...this.items.slice( 0 , this.shown ).map( ( item ) => this.row( item ) ) );
		Dom.show( Dom.get( "up-next-more" ) , this.items.length > this.shown || Boolean( this.after ) );
	},

	left( seconds ) {
		const minutes = Math.max( 1 , Math.round( seconds / 60 ) );
		return minutes < 60 ? House.fill( "up_next.left_minutes" , { minutes: minutes } )
			: House.fill( "up_next.left_hours" , { hours: Math.floor( minutes / 60 ) , minutes: minutes % 60 } );
	},

	detail( item ) {
		return [
			item.season !== null && item.episode !== null ? House.fill( "up_next.episode" , { season: item.season , episode: item.episode } ) : "",
			item.progress > 0 && item.left ? this.left( item.left ) : item.reason,
		].filter( Boolean ).join( " · " );
	},

	row( item ) {
		const art = Dom.el( "span" , { class: "up-next-art" , children: [ Dom.el( "i" , { class: "bi bi-film" , attrs: { "aria-hidden": "true" } } ) ] } );
		if ( item.picture ) {
			const image = Dom.el( "img" , { attrs: { alt: "" , loading: "lazy" , src: Api.upNextPicturePath( this.of , item.id ) } } );
			image.addEventListener( "error" , () => Dom.show( image , false ) );
			art.append( image );
		}
		const label = House.fill( item.plays ? "up_next.play_label" : "up_next.open_label" , { title: item.title } );
		const play = Dom.el( "button" , { class: "btn " + ( item.plays ? "btn-primary" : "btn-outline-secondary" ) , attrs: { type: "button" , "data-write": "" , "aria-label": label , title: label } , children: [
			Dom.el( "i" , { class: "bi bi-" + ( item.plays ? "play-fill" : "box-arrow-up-right" ) , attrs: { "aria-hidden": "true" } } ),
		]});
		Dom.onPress( play , () => this.open( this.of , item ) );
		const bar = Dom.el( "span" , { class: "now-playing-bar" } );
		bar.style.width = ( 100 * ( item.progress || 0 ) ) + "%";
		return Dom.el( "li" , { class: "col" , attrs: { "data-key": "up-next-" + item.id } , children: [
			Dom.el( "div" , { class: "up-next-row app-nested" , children: [ art ,
				Dom.el( "span" , { class: "up-next-words" , children: [
					Dom.el( "span" , { class: "up-next-title" , text: item.title } ),
					Dom.el( "span" , { class: "small text-body-secondary" , text: this.detail( item ) } ),
				]}) , play , bar ] } ),
		]});
	},

	async open( id , item ) {
		try {
			await Api.deviceDo( id , "launch" , { app: item.link } );
			Dom.toast( House.fill( item.plays ? "up_next.playing" : "up_next.opening" , { title: item.title , device: House.deviceName( id ) } ) , "ok" );
		} catch ( error ) { Dom.toast( Dom.worded( error ) , "error" ); }
	},
};
