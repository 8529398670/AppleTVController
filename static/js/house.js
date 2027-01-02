// What the Remote, Scenes, Automations and Schedules screens share: the list
// of devices, the steps editor, and steps in words. app.js calls
// House.init( me ), which starts every screen of theirs.
//
// Device, app and scene names are other people's text: textContent only.
const House = {
	devices: [],
	scenes: [],
	// App ids to names, from every device that has told its list.
	apps: {},
	// Speaker ids to names, from the Apple TVs that are connected.
	speakerNames: {},
	// Which of those are headphones: they play alone.
	headphoneIds: [],
	me: null,

	BUTTONS: [ "up" , "down" , "left" , "right" , "select" , "menu" , "home" , "top_menu" , "play" , "pause" , "play_pause" , "stop" , "next" , "previous",
		"skip_forward" , "skip_backward" , "volume_up" , "volume_down" , "mute" , "channel_up" , "channel_down" , "screensaver" , "guide" , "control_center" ],
	// The ones that can be pressed twice or held.
	HOLDABLE: [ "up" , "down" , "left" , "right" , "select" , "menu" , "home" ],

	async init( me ) {
		if ( !me.devices_enabled ) return;
		this.me = me;
		// "/" opens the remote where there is one.
		Nav.fallback = "remote";
		[ "remote" , "scenes" , "automations" , "schedules" , "history" ].forEach( ( name ) => Dom.show( Dom.get( name + "-panel" ) , true ) );
		if ( this.canEdit() ) Dom.show( Dom.get( "devices-panel" ) , true );
		await this.load();
		const starting = [ Remote.init() , Scenes.init() , Automations.init() , Schedules.init() , WatchHistory.init() ];
		if ( this.canEdit() ) starting.push( Devices.init() );
		await Promise.all( starting );
		this.loadApps();
	},

	// Everyone who may use the remote may change the rest too. Viewers look.
	canEdit() {
		return this.me.role !== "viewer";
	},

	// Names for everything that shows one. Devices and scenes are few.
	async load() {
		const [ devices , scenes ] = await Promise.all( [ Api.devices() , Api.houseList( "scenes" ) ] );
		this.devices = devices.devices;
		this.scenes = scenes.scenes;
		this.devices.forEach( ( device ) => {
			device.favorites.concat( device.app ? [ device.app ] : [] , device.front ? [ device.front ] : [] ).forEach( ( app ) => { this.apps[ app.id ] = app.name; } );
		});
	},

	// For names in the tables and the steps editor's list. One that does not
	// answer leaves its apps showing as ids.
	async loadApps() {
		const withApps = this.devices.filter( ( device ) => device.paired.includes( "companion" ) );
		const lists = await Promise.allSettled( withApps.map( ( device ) => Api.deviceApps( device.id ) ) );
		lists.forEach( ( list ) => {
			if ( list.status === "fulfilled" ) list.value.apps.forEach( ( app ) => { this.apps[ app.id ] = app.name; } );
		});
		const tvs = this.devices.filter( ( device ) => device.can.includes( "speakers" ) );
		const speakers = await Promise.allSettled( tvs.map( ( device ) => Api.deviceSpeakers( device.id ) ) );
		speakers.forEach( ( list ) => {
			if ( list.status !== "fulfilled" ) return;
			list.value.speakers.forEach( ( each ) => { this.speakerNames[ each.id ] = each.id === "self" ? I18n.get( "remote.speakers_own" ) : each.name; } );
			this.headphoneIds = this.headphoneIds.concat( list.value.speakers.filter( ( each ) => each.headphones && !this.headphoneIds.includes( each.id ) ).map( ( each ) => each.id ) );
		});
		Remote.paintLink();
		if ( withApps.length > 0 || tvs.length > 0 ) await Promise.all( [ Automations.refresh() , Schedules.refresh() ] );
	},

	deviceName( id ) {
		const device = this.devices.find( ( each ) => each.id === id );
		return device ? device.name : I18n.get( "steps.gone" );
	},

	speakerName( id ) {
		return this.speakerNames[ id ] || I18n.get( "steps.speakers_gone" );
	},

	sceneName( id ) {
		const scene = this.scenes.find( ( each ) => each.id === id );
		return scene ? scene.name : I18n.get( "steps.gone" );
	},

	// fill( "steps.said_on" , { step , device } ). Functions, so a "$&" in a
	// name stays as typed.
	fill( key , values ) {
		return Object.entries( values ).reduce( ( text , [ name , value ] ) => text.replace( "{" + name + "}" , () => String( value ) ) , I18n.get( key ) );
	},

	icon( name ) {
		return Dom.el( "i" , { class: "bi bi-" + name , attrs: { "aria-hidden": "true" } } );
	},

	// A clock time in the reader's own way of writing it.
	clock( value ) {
		return new Date( value ).toLocaleTimeString( undefined , { hour: "numeric" , minute: "2-digit" } );
	},

	zone() {
		return Intl.DateTimeFormat().resolvedOptions().timeZone;
	},

	dayOptions() {
		return I18n.get( "house.days" ).split( "," ).map( ( label , index ) => ( { value: index , label: label } ) );
	},

	daysText( days ) {
		const names = this.dayOptions();
		if ( days.length === 0 || days.length === 7 ) return I18n.get( "house.every_day" );
		return days.map( ( day ) => names[ day ].label ).join( ", " );
	},

	deviceOptions( first ) {
		return [ { value: "" , label: first } ].concat( this.devices.map( ( device ) => ( { value: device.id , label: device.name } ) ) );
	},

	// ---- steps, in words ----

	sayStep( step ) {
		const said = {
			press: () => this.fill( "steps.said_press" , { button: I18n.get( "steps.button_" + step.button ) } ),
			app: () => this.fill( "steps.said_app" , { app: this.apps[ step.app ] || step.app } ),
			volume: () => this.fill( step.fade ? "steps.said_fade" : "steps.said_volume" , { level: Math.round( step.level ) , seconds: step.fade } ),
			speakers: () => this.fill( "steps.said_speakers" , { names: step.speakers.map( ( each ) => this.speakerName( each ) ).join( ", " ) } ),
			power: () => I18n.get( step.on ? "steps.said_power_on" : "steps.said_power_off" ),
			appearance: () => I18n.get( "steps.said_appearance_" + step.mode ),
			siri: () => this.fill( "steps.said_siri" , { text: step.text } ),
			wait: () => this.fill( "steps.said_wait" , { seconds: step.seconds } ),
			scene: () => this.fill( "steps.said_scene" , { name: this.sceneName( step.scene_id ) } ),
			webhook: () => I18n.get( "steps.said_webhook" ),
		}[ step.type ]();
		return step.device_id ? this.fill( "steps.said_on" , { step: said , device: this.deviceName( step.device_id ) } ) : said;
	},

	saySteps( steps ) {
		const text = steps.map( ( step ) => this.sayStep( step ) ).join( ", " );
		return text.charAt( 0 ).toUpperCase() + text.slice( 1 );
	},

	// How the last run went, for a table or a card.
	sayResult( result ) {
		if ( result === "ok" ) return I18n.get( "house.ok" );
		if ( result === "missed" ) return I18n.get( "house.missed" );
		return result;
	},

	lastRun( record ) {
		const cell = Dom.el( "div" , { children: [ Dom.when( record.last_at , I18n.get( "house.never" ) ) ] } );
		if ( record.last_result && record.last_result !== "ok" ) {
			cell.appendChild( Dom.el( "div" , { class: "small text-danger-emphasis text-break" , text: this.sayResult( record.last_result ) } ) );
		}
		return cell;
	},

	// Says how a run went. It may be a failure the server answered 200 with.
	tellRun( reply ) {
		if ( reply.state === "failed" ) Dom.toast( reply.error , "error" );
		else Dom.toast( I18n.get( reply.state === "running" ? "house.running" : "house.ran" ) , "ok" );
	},

	// ---- the steps editor: a Dom.form field ----

	// options: value (the steps), scenes (whether a step may run a scene or send
	// a webhook), device (the words for "no device of its own").
	stepsField( options ) {
		const list = Dom.el( "ol" , { class: "list-unstyled vstack gap-2 mb-2" } );
		const rows = [];
		const known = Dom.el( "datalist" , { attrs: { id: "steps-apps" } , children: Object.entries( this.apps )
			.sort( ( one , other ) => one[ 1 ].localeCompare( other[ 1 ] ) )
			.map( ( [ id , name ] ) => Dom.el( "option" , { text: name , attrs: { value: id } } ) ) } );
		const paint = () => {
			rows.forEach( ( row , index ) => row.number( index + 1 , index === 0 , index === rows.length - 1 ) );
			Dom.swap( list , ...rows.map( ( row ) => row.element ) );
		};
		const move = ( row , by ) => {
			const from = rows.indexOf( row );
			rows.splice( from , 1 );
			rows.splice( from + by , 0 , row );
			paint();
		};
		const add = ( step ) => {
			rows.push( this.stepRow( step , options , {
				up: ( row ) => move( row , -1 ),
				down: ( row ) => move( row , 1 ),
				remove: ( row ) => { rows.splice( rows.indexOf( row ) , 1 ); paint(); },
			}));
		};
		( options.value && options.value.length ? options.value : [ { type: "press" , button: "play" } ] ).forEach( add );
		paint();
		const more = Dom.el( "button" , { class: "btn btn-sm btn-outline-secondary" , text: I18n.get( "steps.add" ) , attrs: { type: "button" , "data-scroll": "free" } , on: { click: () => {
			add( { type: "press" , button: "select" } );
			paint();
			rows[ rows.length - 1 ].element.querySelector( "select" ).focus();
		}}});
		return {
			name: options.name || "steps",
			element: Dom.el( "fieldset" , { children: [ Dom.el( "legend" , { class: "form-label fs-6" , text: I18n.get( "steps.label" ) } ) , list , more , known ] } ),
			read: () => rows.map( ( row ) => row.read() ),
		};
	},

	// The editor's buttons move the dialog, not the page behind it, which is what
	// data-scroll="free" says.

	// One control of a step, its label over it.
	stepControl( key , control , wide ) {
		control.setAttribute( "aria-label" , I18n.get( key ) );
		return Dom.el( "div" , { class: wide ? "col-12 col-sm-8" : "col-6 col-sm-4" , children: [
			Dom.el( "div" , { class: "form-text mt-0" , text: I18n.get( key ) , attrs: { "aria-hidden": "true" } } ) , control ] } );
	},

	select( options , value ) {
		const control = Dom.el( "select" , { class: "form-select" , children: options.map( ( option ) => Dom.el( "option" , { text: option.label , attrs: { value: option.value } } ) ) } );
		control.value = value;
		// What a step named may be gone by now: the first choice, never a blank.
		if ( control.selectedIndex < 0 ) control.selectedIndex = 0;
		return control;
	},

	input( type , value , attrs ) {
		const control = Dom.el( "input" , { class: "form-control" , attrs: { type: type , ...attrs } } );
		control.value = value;
		return control;
	},

	stepRow( step , options , on ) {
		const types = [ "press" , "app" , "volume" , "speakers" , "power" , "appearance" , "siri" , "wait" ].concat( options.scenes ? [ "scene" , "webhook" ] : [] );
		const type = this.select( types.map( ( name ) => ( { value: name , label: I18n.get( "steps." + name ) } ) ) , step.type );
		const fields = Dom.el( "div" , { class: "row g-2 mt-0" } );
		let read = () => ( {} );
		const build = ( from ) => {
			const made = this.stepFields( type.value , from , options );
			read = made.read;
			Dom.swap( fields , ...made.controls );
		};
		type.addEventListener( "change" , () => build( {} ) );
		build( step );
		const button = ( icon , press ) => Dom.el( "button" , { class: "btn btn-sm btn-outline-secondary" , attrs: { type: "button" , "data-scroll": "free" } , children: [ this.icon( icon ) ] , on: { click: () => press( row ) } } );
		const [ up , down , remove ] = [ button( "arrow-up" , on.up ) , button( "arrow-down" , on.down ) , button( "trash" , on.remove ) ];
		const row = {
			element: Dom.el( "li" , { class: "app-nested p-2" , children: [
				Dom.el( "div" , { class: "d-flex gap-2" , children: [ type , up , down , remove ] } ) , fields ] } ),
			read: () => Object.assign( { type: type.value } , read() ),
			number( number , first , last ) {
				type.setAttribute( "aria-label" , I18n.get( "steps.type_label" ).replace( "{number}" , number ) );
				[ [ up , "up" ] , [ down , "down" ] , [ remove , "remove" ] ].forEach( ( [ each , key ] ) => {
					each.setAttribute( "aria-label" , I18n.get( "steps." + key ).replace( "{number}" , number ) );
				});
				up.disabled = first;
				down.disabled = last;
				remove.disabled = first && last;
			},
		};
		return row;
	},

	// The controls a type of step has, and how to read them back.
	stepFields( type , step , options ) {
		const device = this.select( this.deviceOptions( options.device ) , step.device_id || "" );
		const onDevice = ( values ) => ( device.value ? { ...values , device_id: device.value } : values );
		const where = this.stepControl( "steps.device_label" , device );
		if ( type === "press" ) {
			const button = this.select( this.BUTTONS.map( ( name ) => ( { value: name , label: I18n.get( "steps.button_" + name ) } ) ) , step.button || "select" );
			const action = this.select( [ "tap" , "double" , "hold" ].map( ( name ) => ( { value: name , label: I18n.get( "steps.action_" + name ) } ) ) , step.action || "tap" );
			const sync = () => {
				action.disabled = !this.HOLDABLE.includes( button.value );
				if ( action.disabled ) action.value = "tap";
			};
			button.addEventListener( "change" , sync );
			sync();
			return { controls: [ this.stepControl( "steps.button_label" , button ) , this.stepControl( "steps.action_label" , action ) , where ],
				read: () => onDevice( { button: button.value , action: action.value } ) };
		}
		if ( type === "app" ) {
			const app = this.input( "text" , step.app || "" , { list: "steps-apps" , maxlength: "2000" , placeholder: I18n.get( "steps.app_help" ) , required: "" } );
			return { controls: [ this.stepControl( "steps.app_label" , app , true ) , where ] , read: () => onDevice( { app: app.value.trim() } ) };
		}
		if ( type === "volume" ) {
			const level = this.input( "number" , step.level ?? 30 , { min: "0" , max: "100" , required: "" } );
			const fade = this.input( "number" , step.fade ?? 0 , { min: "0" , max: "60" , step: "0.5" } );
			return { controls: [ this.stepControl( "steps.level_label" , level ) , this.stepControl( "steps.fade_label" , fade ) , where ],
				read: () => onDevice( { level: Number( level.value ) , ...( Number( fade.value ) > 0 ? { fade: Number( fade.value ) } : {} ) } ) };
		}
		if ( type === "speakers" ) {
			const known = Object.entries( this.speakerNames );
			( step.speakers || [] ).forEach( ( id ) => { if ( !this.speakerNames[ id ] ) known.push( [ id , this.speakerName( id ) ] ); } );
			const boxes = known.map( ( [ id , name ] ) => {
				const box = Dom.el( "input" , { class: "form-check-input" , attrs: { type: "checkbox" } } );
				box.checked = ( step.speakers || [] ).includes( id );
				return { id: id , box: box , row: Dom.el( "label" , { class: "form-check" , children: [ box , Dom.el( "span" , { class: "form-check-label" , text: name } ) ] } ) };
			});
			return { controls: [ Dom.el( "div" , { class: "col-12" , children: boxes.map( ( each ) => each.row ) } ) , where ],
				read: () => onDevice( { speakers: boxes.filter( ( each ) => each.box.checked ).map( ( each ) => each.id ) } ) };
		}
		if ( type === "power" ) {
			const on = this.select( [ { value: "on" , label: I18n.get( "steps.power_on" ) } , { value: "off" , label: I18n.get( "steps.power_off" ) } ] , step.on === false ? "off" : "on" );
			return { controls: [ this.stepControl( "steps.power_label" , on ) , where ] , read: () => onDevice( { on: on.value === "on" } ) };
		}
		if ( type === "appearance" ) {
			const mode = this.select( [ "light" , "dark" ].map( ( name ) => ( { value: name , label: I18n.get( "remote.appearance_" + name ) } ) ) , step.mode || "dark" );
			return { controls: [ this.stepControl( "steps.power_label" , mode ) , where ] , read: () => onDevice( { mode: mode.value } ) };
		}
		if ( type === "siri" ) {
			const text = this.input( "text" , step.text || "" , { maxlength: "200" , placeholder: I18n.get( "steps.text_help" ) , required: "" } );
			return { controls: [ this.stepControl( "steps.text_label" , text , true ) , where ] , read: () => onDevice( { text: text.value.trim() } ) };
		}
		if ( type === "wait" ) {
			const seconds = this.input( "number" , step.seconds ?? 2 , { min: "0.1" , max: "120" , step: "0.1" , required: "" } );
			return { controls: [ this.stepControl( "steps.seconds_label" , seconds ) ] , read: () => ( { seconds: Number( seconds.value ) } ) };
		}
		if ( type === "scene" ) {
			const scene = this.select( this.scenes.map( ( each ) => ( { value: each.id , label: each.name } ) ) , step.scene_id || "" );
			return { controls: [ this.stepControl( "steps.scene_label" , scene ) , where ] , read: () => onDevice( { scene_id: scene.value } ) };
		}
		const message = this.input( "text" , step.message || "" , { maxlength: "200" } );
		return { controls: [ this.stepControl( "steps.message_label" , message , true ) ] , read: () => ( { message: message.value.trim() } ) };
	},

	// ---- saving and deleting, the same for the three lists ----

	// wanted is everything about it. An edit can be undone: the old values go
	// back, on top of the version the edit made.
	async save( kind , before , wanted , label , refresh ) {
		const saved = await Api.houseSave( kind , before && before.id , before ? { ...wanted , version: before.version } : wanted );
		await refresh();
		if ( !before ) return;
		const old = {};
		Object.keys( wanted ).forEach( ( key ) => { old[ key ] = before[ key ] ?? ( key === "at" ? "" : before[ key ] ); } );
		let version = saved.version;
		const put = async ( values ) => {
			version = ( await Api.houseSave( kind , before.id , { ...values , version: version } ) ).version;
			await refresh();
		};
		Undo.record( { label: I18n.get( label ) , toast: true , undo: () => put( old ) , redo: () => put( wanted ) } );
	},

	async remove( kind , record , label , refresh ) {
		const act = async ( what ) => {
			await Api.houseDo( kind , record.id , what );
			await refresh();
		};
		try {
			await act( "delete" );
		} catch ( error ) {
			App.showError( error.message );
			return;
		}
		Undo.record( { label: I18n.get( label ) , toast: true , undo: () => act( "restore" ) , redo: () => act( "delete" ) } );
	},

	// A table row's button.
	button( text , tone , press ) {
		return Dom.el( "button" , { class: "btn btn-sm btn-outline-" + tone , text: text , attrs: { type: "button" } , on: { click: press } } );
	},

	// Puts rows in a table at once, or the line that says there are none.
	fillTable( id , rows ) {
		const table = Dom.get( id );
		Dom.swap( table.querySelector( "tbody" ) , ...rows );
		if ( rows.length === 0 ) Pager.empty( table );
		Pager.label( id );
	},
};
