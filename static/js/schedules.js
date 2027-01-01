// The Schedules screen: steps at a set time, every week or once. Sleep timers
// are listed too, and set on the remote.
const Schedules = {
	async init() {
		Dom.show( Dom.get( "schedules-tools" ) , House.canEdit() );
		Dom.show( Dom.get( "schedules-actions" ) , House.canEdit() );
		Dom.onPress( Dom.get( "schedules-new" ) , () => this.edit( null ) );
		Changes.watch( "schedules" , { screen: "schedules" , refresh: () => this.refresh() } );
		await this.refresh();
	},

	async refresh() {
		const rows = ( await Api.houseList( "schedules" ) ).schedules;
		House.fillTable( "schedules-table" , rows.map( ( each ) => this.row( each ) ) );
	},

	when( schedule ) {
		if ( schedule.sleep ) return I18n.get( "schedules.sleep_note" );
		if ( schedule.at ) return new Date( schedule.at ).toLocaleString( undefined , { dateStyle: "medium" , timeStyle: "short" } );
		const weekly = House.fill( "schedules.said_weekly" , { days: House.daysText( schedule.days ) , time: schedule.time } );
		return schedule.zone === House.zone() ? weekly : weekly + " (" + schedule.zone + ")";
	},

	// Dom.when says how long ago, which for a time to come is a day too coarse.
	next( schedule ) {
		if ( !schedule.next_at ) return I18n.get( "schedules.not_planned" );
		return new Date( schedule.next_at ).toLocaleString( undefined , { weekday: "short" , month: "short" , day: "numeric" , hour: "numeric" , minute: "2-digit" } );
	},

	row( schedule ) {
		const cells = [
			Dom.el( "td" , { children: [ Dom.el( "div" , { text: schedule.name } ),
				Dom.badge( I18n.get( schedule.enabled ? "house.switched_on" : "house.switched_off" ) , schedule.enabled ? "success" : "secondary" ) ] } ),
			Dom.el( "td" , { text: this.when( schedule ) } ),
			Dom.el( "td" , { text: House.saySteps( schedule.steps ) } ),
			Dom.el( "td" , { text: this.next( schedule ) } ),
			Dom.el( "td" , { children: [ House.lastRun( schedule ) ] } ),
		];
		if ( House.canEdit() ) cells.push( Dom.el( "td" , { children: [ Dom.rowActions( schedule.name , schedule.sleep ? [] : [
			House.button( I18n.get( "house.edit" ) , "secondary" , () => this.edit( schedule ) ),
			House.button( I18n.get( schedule.enabled ? "house.turn_off" : "house.turn_on" ) , "secondary" , () => this.toggle( schedule ) ),
			House.button( I18n.get( "house.delete" ) , "danger" , () => House.remove( "schedules" , schedule , "undo.deleted_schedule" , () => this.refresh() ) ),
		])]}));
		return Dom.el( "tr" , { attrs: { "data-key": "schedule-" + schedule.id } , children: cells } );
	},

	async toggle( schedule ) {
		const { name , days , time , at , zone , steps } = schedule;
		try {
			await House.save( "schedules" , schedule , { name , days , time , at: at || "" , zone , steps , enabled: !schedule.enabled } , "undo.switch_schedule" , () => this.refresh() );
		} catch ( error ) { App.showError( error.message ); }
	},

	// datetime-local wants the local time, with no zone.
	localInput( value ) {
		const date = new Date( value );
		return new Date( date.getTime() - date.getTimezoneOffset() * 60000 ).toISOString().slice( 0 , 16 );
	},

	edit( schedule ) {
		const first = Remote.chosen ? { device_id: Remote.chosen } : {};
		const now = schedule || { name: "" , days: [ 0 , 1 , 2 , 3 , 4 , 5 , 6 ] , time: "22:00" , at: null , zone: House.zone() , steps: [ { type: "power" , on: false , ...first } ] , enabled: true };
		const weekly = [
			Dom.formField( { name: "days" , label: I18n.get( "house.days_label" ) , type: "checks" , value: now.days , options: House.dayOptions() } , "schedule-days" ),
			Dom.formField( { name: "time" , label: I18n.get( "schedules.time_label" ) , type: "time" , value: now.time } , "schedule-time" ),
			Dom.formField( { name: "zone" , label: I18n.get( "house.zone_label" ) , value: now.zone } , "schedule-zone" ),
		];
		const once = [ Dom.formField( { name: "at" , label: I18n.get( "schedules.at_label" ) , type: "datetime-local" , value: now.at ? this.localInput( now.at ) : "" } , "schedule-at" ) ];
		const repeat = House.select( [ "weekly" , "once" ].map( ( each ) => ( { value: each , label: I18n.get( "schedules.repeat_" + each ) } ) ) , now.at ? "once" : "weekly" );
		repeat.id = "schedule-repeat";
		const sync = () => {
			weekly.forEach( ( field ) => Dom.show( field.element , repeat.value === "weekly" ) );
			once.forEach( ( field ) => Dom.show( field.element , repeat.value === "once" ) );
		};
		repeat.addEventListener( "change" , sync );
		sync();
		const values = ( fields ) => Object.fromEntries( fields.map( ( field ) => [ field.name , field.read() ] ) );
		const when = {
			name: "when",
			element: Dom.el( "div" , { class: "vstack gap-3" , children: [
				Dom.el( "div" , { children: [ Dom.el( "label" , { class: "form-label" , text: I18n.get( "schedules.repeat_label" ) , attrs: { for: repeat.id } } ) , repeat ] } ),
				...weekly.map( ( field ) => field.element ) , ...once.map( ( field ) => field.element ) ] } ),
			read: () => {
				if ( repeat.value === "weekly" ) return { ...values( weekly ) , at: "" };
				const at = values( once ).at;
				return { days: [] , time: "" , zone: now.zone , at: at ? new Date( at ).toISOString() : "" };
			},
		};
		return Dom.form( {
			wide: true,
			title: schedule ? House.fill( "schedules.edit_heading" , { name: schedule.name } ) : I18n.get( "schedules.new_heading" ),
			fields: [
				{ name: "name" , label: I18n.get( "house.name_label" ) , value: now.name , required: true , maxLength: 60 },
				when,
				House.stepsField( { value: now.steps , scenes: true , device: I18n.get( "schedules.step_device" ) } ),
				{ name: "enabled" , label: I18n.get( "house.enabled_label" ) , type: "checkbox" , value: now.enabled },
			],
			save: ( { name , when: at , steps , enabled } ) => House.save( "schedules" , schedule , { name , steps , enabled , ...at } , "undo.edit_schedule" , () => this.refresh() ),
		});
	},
};
