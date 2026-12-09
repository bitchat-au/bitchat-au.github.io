<script lang="ts">
	import { scope } from '@i18n';
	import { COMMON_IMAGES, getImageCaption, packImage } from '../../helpers/images';
	import {
		encodeFeatures,
		featureList,
		Features,
		getAllChildren,
		getAllParents
	} from '../../services/features.svelte';
	import { SvelteSet } from 'svelte/reactivity';
	import { copyToClipboard } from '../../helpers/clipboard';
	import ImageMatrixRenderer from '../Components/ImageMatrixRenderer.svelte';

	const scopedT = scope('teacher');
	const featuresT = scope('features');

	let currentStep: 'images' | 'features' | 'share' = $state('images');
	let selectedFeatures = new SvelteSet<Features>();
	let selectedImages = new SvelteSet<string>([
		packImage(COMMON_IMAGES.HAPPY),
		packImage(COMMON_IMAGES.SAD)
	]);
	const hasSelectedFeatures = $derived(selectedFeatures.size > 0);
	const hasMinimumImages = $derived(selectedImages.size >= 2);
	const commonImages = Object.entries(COMMON_IMAGES)
		.filter(([name]) => name !== 'FULL' && name !== 'EMPTY')
		.map(([, image]) => ({ image, code: packImage(image) }))
		.filter((item, index, images) => images.findIndex(({ code }) => code === item.code) === index);
	const featureCode = $derived(encodeFeatures(Array.from(selectedFeatures)));
	const shareableLink = $derived.by(() => {
		const url = new URL(window.location.origin);
		if (hasSelectedFeatures) {
			url.searchParams.set('features', encodeFeatures(Array.from(selectedFeatures)));
		}
		url.searchParams.set('images', Array.from(selectedImages).join(','));
		return url.toString();
	});
	const featuresToShow = $derived(featureList.filter((feature) => !feature.hidden));

	const copyCode = () => copyToClipboard(featureCode).then(() => alert(scopedT('copiedCode')));
	const copyLink = () => copyToClipboard(shareableLink).then(() => alert(scopedT('copiedLink')));

	const toggleImage = (code: string) => {
		if (selectedImages.has(code)) {
			selectedImages.delete(code);
		} else {
			selectedImages.add(code);
		}
	};

	const toggleFeature = (feature: Features) => {
		if (selectedFeatures.has(feature)) {
			selectedFeatures.delete(feature);
			getAllChildren(feature).forEach((child) => selectedFeatures.delete(child));
		} else {
			selectedFeatures.add(feature);
			getAllParents(feature).forEach((parent) => selectedFeatures.add(parent));
		}
	};
</script>

<main>
	<header class="page-header">
		<div>
			<h1>{scopedT('title')}</h1>
			<p class="subheading">{scopedT('subtitle')}</p>
		</div>
	</header>

	<nav class="step-navigation" aria-label={scopedT('navigation')}>
		<button
			class:active={currentStep === 'images'}
			aria-current={currentStep === 'images' ? 'step' : undefined}
			onclick={() => (currentStep = 'images')}
		>
			<span class="step-number">1</span>
			<span>{scopedT('startingImages')}</span>
		</button>
		<button
			class:active={currentStep === 'features'}
			disabled={!hasMinimumImages}
			aria-current={currentStep === 'features' ? 'step' : undefined}
			onclick={() => (currentStep = 'features')}
		>
			<span class="step-number">2</span>
			<span>{scopedT('allFeatures')}</span>
		</button>
		<button
			class:active={currentStep === 'share'}
			disabled={!hasMinimumImages}
			aria-current={currentStep === 'share' ? 'step' : undefined}
			onclick={() => (currentStep = 'share')}
		>
			<span class="step-number">3</span>
			<span>{scopedT('share')}</span>
		</button>
	</nav>

	<section class="step-content">
		{#if currentStep === 'images'}
			<h2>{scopedT('startingImages')}</h2>
			<p class="subheading">{scopedT('startingImagesDescription')}</p>
			{#if !hasMinimumImages}
				<p class="selection-warning" role="status">{scopedT('minimumImages')}</p>
			{/if}

			<div class="image-options">
				{#each commonImages as { image, code } (code)}
					<button
						type="button"
						class:selected={selectedImages.has(code)}
						class="image-option no-style"
						aria-label={getImageCaption(image)}
						aria-pressed={selectedImages.has(code)}
						onclick={() => toggleImage(code)}
					>
						<ImageMatrixRenderer matrix={image} />
					</button>
				{/each}
			</div>
		{:else if currentStep === 'features'}
			<h2>{scopedT('allFeatures')}</h2>
			<p class="subheading">{scopedT('selectedFeaturesDescription')}</p>

			<ul class="feature-list">
				{#each featuresToShow as { key, depth, passwords } (key)}
					<li style="margin-left: {depth * 16}px">
						<label for={key}>
							<input
								type="checkbox"
								id={key}
								checked={selectedFeatures.has(key)}
								onchange={() => toggleFeature(key)}
							/>

							<div>
								<p class="title">{featuresT(key)}</p>
								<p class="muted">{featuresT(['descriptions', key])}</p>
								<div class="passwords">
									<span>{scopedT('passwords')}</span>
									<ul>
										{#each passwords as password, idx (password + idx)}
											<li><code>{password}</code></li>
										{/each}
									</ul>
								</div>
							</div>
						</label>
					</li>
				{/each}
			</ul>
		{:else}
			<h2>{scopedT('share')}</h2>
			<p class="subheading">{scopedT('shareDescription')}</p>

			<div class="share-section">
				<div class="share-item">
					<h3>{scopedT('copyLink')}</h3>
					<p class="output link">{shareableLink}</p>
					<button onclick={copyLink} class="large">{scopedT('copyLink')}</button>
				</div>
				{#if hasSelectedFeatures}
					<div class="share-item">
						<h3>{scopedT('selectedFeatures')}</h3>
						<p class="muted">{scopedT('selectedFeaturesDescription')}</p>
						<div class="feature-codes">
							<p class="output code">{featureCode}</p>
							<button onclick={copyCode} class="large">{scopedT('copyCode')}</button>
						</div>
					</div>
				{/if}
			</div>
		{/if}
	</section>

	<div class="step-actions">
		<button
			class="secondary"
			disabled={currentStep === 'images'}
			onclick={() => (currentStep = currentStep === 'share' ? 'features' : 'images')}
		>
			{scopedT('back')}
		</button>
		{#if currentStep !== 'share'}
			<button
				class="large"
				disabled={currentStep === 'images' && !hasMinimumImages}
				onclick={() => (currentStep = currentStep === 'images' ? 'features' : 'share')}
			>
				{scopedT('next')}
			</button>
		{/if}
	</div>
</main>

<style>
	main {
		padding: 24px;
		height: auto;
	}

	.page-header {
		margin-bottom: 1.5rem;

		h1 {
			margin-bottom: 0.25rem;
		}
	}

	.step-navigation {
		display: flex;
		gap: 0.5rem;
		border-bottom: 1px solid var(--stroke);
		margin-bottom: 1.5rem;
		overflow-x: auto;

		button {
			display: flex;
			align-items: center;
			gap: 0.5rem;
			padding: 0.75rem 1rem;
			color: var(--muted-grey);
			background: transparent;
			border: 0;
			border-bottom: 3px solid transparent;
			white-space: nowrap;

			&:disabled {
				opacity: 0.5;
				cursor: not-allowed;
			}

			&.active {
				color: var(--fg);
				border-bottom-color: var(--accent);
			}

			&:hover {
				background-color: hsl(from var(--bg) h s calc(l * 0.4) / 20%) !important;
			}

			&:active {
				background-color: hsl(from var(--bg) h s calc(l * 0.4) / 40%) !important;
			}
		}

		.step-number {
			display: inline-flex;
			justify-content: center;
			align-items: center;
			min-width: 1.5rem;
			height: 1.5rem;
			border-radius: 50%;
			background: hsl(from var(--bg) h s calc(l * 0.7));
		}

		button:focus-visible {
			outline: 2px solid var(--white);
			outline-offset: 2px;
		}
	}

	.step-content {
		min-height: 20rem;
	}

	input {
		accent-color: var(--accent);
	}

	.feature-codes {
		display: flex;
		gap: 1rem;
		flex-wrap: wrap;
	}

	.image-options {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(80px, 110px));
		gap: 1rem;
		margin: 1.5rem 0;

		.image-option {
			padding: 0.2rem;
			border: 3px solid transparent;
			border-radius: 0.7rem;
			background: transparent;
			display: flex;

			&.selected {
				border-color: var(--accent);
				padding: 0.4rem;
			}

			&:hover {
				background-color: hsl(from var(--bg) h s calc(l * 0.4) / 30%);
			}

			&:focus-visible {
				outline: 1px solid var(--white);
				outline-offset: 2px;
			}

			:global(svg) {
				width: 100%;
			}
		}
	}

	.selection-warning {
		color: var(--danger);
		margin-top: 0.75rem;
	}

	.feature-list {
		list-style: none;
		padding: 0;

		li {
			margin-bottom: 1rem;

			label {
				display: flex;
				align-items: flex-start;
				gap: 1rem;
				cursor: pointer;

				.title {
					font-family: var(--heading);
					font-size: 1.5rem;
					margin: 0;
				}
			}
		}
	}

	.output {
		font-family: var(--mono);
		background-color: hsl(from var(--bg) h s calc(l * 0.7));
		border: 1px solid var(--stroke);
		overflow-x: auto;
		white-space: nowrap;
		scrollbar-width: thin;
		text-align: start;
		padding: 0.5rem;
		flex-grow: 1;

		&.code {
			width: 200px;
			flex-grow: 0;
		}
	}

	.share-section {
		display: grid;
		gap: 1.5rem;
		max-width: 900px;
	}

	.share-item {
		padding: 1rem;
		border: 1px solid var(--stroke);
		border-radius: 0.5rem;

		h3 {
			margin-top: 0;
		}
	}

	.step-actions {
		display: flex;
		justify-content: space-between;
		margin-top: 2rem;
		padding-top: 1rem;
		border-top: 1px solid var(--stroke);
	}

	.passwords {
		display: flex;
		color: var(--muted-grey);
		gap: 0.5rem;

		ul {
			list-style: none;
			padding: 0;
			margin: 0;
			display: flex;
			gap: 0.5rem;

			code {
				font-family: var(--mono);
				background-color: hsl(from var(--bg) h s calc(l * 0.7));
				border: 1px solid var(--stroke);
				padding: 0.125rem 0.25rem;
			}
		}
	}
</style>
