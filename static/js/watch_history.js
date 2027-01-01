// The History screen. Not called History: that is the browser's own.
const WatchHistory = {
	table: "history-table",

	async init() {
		const device = Dom.get( "history-device" );
		Dom.swap( device , ...House.deviceOptions( I18n.get( "history.device_all" ) ).map( ( option ) => Dom.el( "option" , { text: option.label , attrs: { value: option.value } } ) ) );
		device.addEventListener( "change" , () => {
			Pager.filters[ this.table ] = device.value ? { device_id: device.value } : {};
			this.refresh();
		});
		Pager.search( this.table , "history-search" , () => this.refresh() );
		Pager.sortable( this.table , () => this.refresh() );
		// Only from the top: someone reading further down keeps their place.
		Changes.watch( "history" , { screen: "history" , refresh: () => this.refresh() , hold: () => window.scrollY > 200 } );
		await this.refresh();
	},

	length( seconds ) {
		if ( seconds < 60 ) return House.fill( "history.seconds" , { seconds: seconds } );
		const minutes = Math.round( seconds / 60 );
		if ( minutes < 60 ) return House.fill( "history.minutes" , { minutes: minutes } );
		return House.fill( "history.hours" , { hours: Math.floor( minutes / 60 ) , minutes: minutes % 60 } );
	},

	async refresh() {
		const body = Dom.get( this.table ).querySelector( "tbody" );
		const page = await Pager.load( this.table , "history" , ( offset ) => Api.history( offset , Pager.params( this.table ) ) , ( entry ) => body.appendChild( this.row( entry ) ) );
		if ( page ) Dom.text( Dom.get( "history-total" ) , page.seconds > 0 ? House.fill( "history.total" , { time: this.length( page.seconds ) } ) : "" );
	},

	row( entry ) {
		const under = Remote.subtitle( entry );
		const remove = House.button( I18n.get( "house.delete" ) , "danger" , () => this.remove( entry ) );
		remove.setAttribute( "data-write" , "" );
		return Dom.el( "tr" , { attrs: { "data-key": "history-" + entry.id } , children: [
			Dom.el( "td" , { class: "text-break" , children: [
				Dom.el( "div" , { text: entry.title || I18n.get( "history.untitled" ) } ),
				under ? Dom.el( "div" , { class: "small text-body-secondary" , text: under } ) : null ].filter( Boolean ) } ),
			Dom.el( "td" , { text: entry.app_name } ),
			Dom.el( "td" , { text: entry.device_name } ),
			Dom.el( "td" , { children: [ Dom.when( entry.started_at ) ] } ),
			Dom.el( "td" , { class: "text-nowrap" , text: this.length( entry.seconds ) } ),
			Dom.el( "td" , { children: [ Dom.rowActions( entry.title , [ remove ] ) ] } ),
		]});
	},

	async remove( entry ) {
		const act = async ( what ) => {
			await Api.historyDo( entry.id , what );
			await this.refresh();
		};
		try {
			await act( "delete" );
		} catch ( error ) {
			App.showError( error.message );
			return;
		}
		Undo.record( { label: I18n.get( "undo.deleted_history" ) , toast: true , undo: () => act( "restore" ) , redo: () => act( "delete" ) } );
	},
};
