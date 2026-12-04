/* Holuwer: pick which of two Wikimedia numbers is larger. */
( function () {
	'use strict';

	const { createApp } = Vue;
	const { CdxButton, CdxMessage } = window.codex;

	const STATS_KEY = 'holuwer:stats';
	const SHARE_URL = 'https://holuwer.toolforge.org';
	const numberFormat = new Intl.NumberFormat( 'en' );

	// Local storage can be missing or blocked. The game must still work then.
	function readStorage( key, fallback ) {
		try {
			const stored = localStorage.getItem( key );
			return stored ? JSON.parse( stored ) : fallback;
		} catch ( e ) {
			return fallback;
		}
	}

	function writeStorage( key, value ) {
		try {
			localStorage.setItem( key, JSON.stringify( value ) );
		} catch ( e ) {}
	}

	function progressKey( gameDate ) {
		return 'holuwer:progress:' + gameDate;
	}

	function previousDate( isoDate ) {
		const date = new Date( isoDate + 'T00:00:00Z' );
		date.setUTCDate( date.getUTCDate() - 1 );
		return date.toISOString().slice( 0, 10 );
	}

	createApp( {
		components: { CdxButton, CdxMessage },
		data() {
			return {
				game: null,
				loadError: '',
				choices: [],
				pairIndex: 0,
				stats: readStorage( STATS_KEY, { played: 0, streak: 0, maxStreak: 0, lastCompletedDate: null } ),
				copied: false
			};
		},
		computed: {
			pair() {
				return this.game && this.game.pairs[ this.pairIndex ];
			},
			isAnswered() {
				return this.choices[ this.pairIndex ] !== undefined;
			},
			isFinished() {
				return this.game && this.pairIndex >= this.game.pairs.length;
			},
			score() {
				return this.choices.filter( ( side, index ) => this.isCorrect( index ) ).length;
			},
			shareText() {
				const squares = this.choices.map( ( side, index ) => this.isCorrect( index ) ? '🟩' : '🟥' );
				return 'Holuwer ' + this.game.date + ' ' + this.score + '/' + this.game.pairs.length +
					'\n' + squares.join( '' ) + '\n' + SHARE_URL;
			}
		},
		methods: {
			formatNumber( value ) {
				return numberFormat.format( value );
			},
			largerSide( pair ) {
				return pair.left.value > pair.right.value ? 'left' : 'right';
			},
			isCorrect( index ) {
				return this.choices[ index ] === this.largerSide( this.game.pairs[ index ] );
			},
			choose( side ) {
				if ( this.isAnswered ) {
					return;
				}
				this.choices.push( side );
				writeStorage( progressKey( this.game.date ), this.choices );
				if ( this.choices.length === this.game.pairs.length ) {
					this.recordCompletion();
				}
			},
			optionClass( side ) {
				if ( !this.isAnswered ) {
					return {};
				}
				return {
					'holuwer-option--larger': this.largerSide( this.pair ) === side,
					'holuwer-option--chosen': this.choices[ this.pairIndex ] === side
				};
			},
			next() {
				this.pairIndex++;
			},
			recordCompletion() {
				const stats = this.stats;
				if ( stats.lastCompletedDate === this.game.date ) {
					return;
				}
				stats.streak = stats.lastCompletedDate === previousDate( this.game.date ) ? stats.streak + 1 : 1;
				stats.maxStreak = Math.max( stats.maxStreak, stats.streak );
				stats.played++;
				stats.lastCompletedDate = this.game.date;
				writeStorage( STATS_KEY, stats );
			},
			copyResult() {
				navigator.clipboard.writeText( this.shareText ).then( () => {
					this.copied = true;
				} );
			}
		},
		mounted() {
			fetch( 'api/today' )
				.then( ( response ) => response.json().then( ( body ) => {
					if ( !response.ok ) {
						throw new Error( body.error || 'The game could not be loaded.' );
					}
					return body;
				} ) )
				.then( ( game ) => {
					this.game = game;
					this.choices = readStorage( progressKey( game.date ), [] ).slice( 0, game.pairs.length );
					this.pairIndex = this.choices.length;
				} )
				.catch( ( error ) => {
					this.loadError = error.message;
				} );
		},
		template: `
			<main class="holuwer">
				<header class="holuwer-header">
					<h1>Higher or Lower for Users With Extended Rights</h1>
					<p>Which number is larger?</p>
				</header>

				<cdx-message v-if="loadError" type="error">{{ loadError }}</cdx-message>
				<p v-else-if="!game">Loading…</p>

				<section v-else-if="!isFinished" class="holuwer-round">
					<p class="holuwer-progress">{{ pairIndex + 1 }} of {{ game.pairs.length }}</p>
					<div class="holuwer-options">
						<button
							v-for="side in [ 'left', 'right' ]"
							:key="side"
							type="button"
							class="holuwer-option"
							:class="optionClass( side )"
							:disabled="isAnswered"
							@click="choose( side )"
						>
							<span class="holuwer-option__label">{{ pair[ side ].label }}</span>
							<span v-if="isAnswered" class="holuwer-option__value">{{ formatNumber( pair[ side ].value ) }}</span>
							<span v-if="isAnswered && pair[ side ].note" class="holuwer-option__note">{{ pair[ side ].note }}</span>
						</button>
					</div>
					<template v-if="isAnswered">
						<cdx-message :type="isCorrect( pairIndex ) ? 'success' : 'error'">
							{{ isCorrect( pairIndex ) ? 'Correct!' : 'Not quite.' }}
						</cdx-message>
						<p class="holuwer-sources">
							Sources:
							<template v-for="( side, index ) in [ 'left', 'right' ]" :key="side">
								<span v-if="index"> · </span>
								<a v-if="pair[ side ].source_url" :href="pair[ side ].source_url" target="_blank" rel="noopener">{{ pair[ side ].label }}</a>
								<span v-else>{{ pair[ side ].label }}</span>
							</template>
						</p>
						<div class="holuwer-next">
							<cdx-button action="progressive" weight="primary" @click="next">
								{{ pairIndex + 1 < game.pairs.length ? 'Next pair' : 'See results' }}
							</cdx-button>
						</div>
					</template>
				</section>

				<section v-else class="holuwer-results">
					<h2>{{ score }} / {{ game.pairs.length }}</h2>
					<pre class="holuwer-share">{{ shareText }}</pre>
					<cdx-button action="progressive" weight="primary" @click="copyResult">
						{{ copied ? 'Copied!' : 'Copy result' }}
					</cdx-button>
					<p class="holuwer-stats">
						Played: {{ stats.played }} · Streak: {{ stats.streak }} · Best streak: {{ stats.maxStreak }}
					</p>
					<p>Come back tomorrow for a new game.</p>
				</section>

				<footer class="holuwer-footer">
					Data as of {{ game ? game.generated_at.replace( 'T', ' ' ).slice( 0, 16 ) + ' UTC' : '…' }} ·
					<a href="https://github.com/Samwalton9/holuwer">Source code</a> ·
					Vibecoded by <a href="https://en.wikipedia.org/wiki/User:Samwalton9">Samwalton9</a>
				</footer>
			</main>
		`
	} ).mount( '#app' );
}() );
