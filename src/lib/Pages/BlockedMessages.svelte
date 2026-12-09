<script lang="ts">
	import { scope } from '@i18n';
	import { areImagesEqual, COMMON_IMAGES } from '../../helpers/images';
	import { blockedImagesService } from '../../services/blocked_images.svelte';
	import { userImages } from '../../services/user_images.svelte';
	import ImageMatrixRenderer from '../Components/ImageMatrixRenderer.svelte';

	const scopedT = scope('blockedMessages');
	const selectableImages = $derived(
		[COMMON_IMAGES.HAPPY, COMMON_IMAGES.SAD, ...userImages].filter(
			(image, index, images) =>
				images.findIndex((candidate) => areImagesEqual(candidate, image)) === index
		)
	);
</script>

<main>
	<header>
		<h2>{scopedT('title')}</h2>
		<p>{scopedT('description')}</p>
	</header>

	<div class="image-list">
		{#each selectableImages as image (image.map((row) => row.join('')).join(''))}
			{@const blocked = blockedImagesService.isBlocked(image)}
			<label class:blocked class="image-option">
				<ImageMatrixRenderer matrix={image} class="preview" padding={16} />
				<input
					type="checkbox"
					checked={blocked}
					aria-label={scopedT('toggleImage')}
					onchange={() => blockedImagesService.toggle(image)}
				/>
			</label>
		{/each}
	</div>
</main>

<style>
	main {
		display: flex;
		flex-direction: column;
		gap: 1rem;
		width: 100%;
		height: 100%;
		min-height: 0;
		overflow: auto;
		padding: 0.75rem;
	}

	header {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	h2 {
		margin: 0;
	}

	.image-list {
		display: flex;
		flex-wrap: wrap;
		align-content: flex-start;
		gap: 1rem;
	}

	.image-option {
		position: relative;
		display: flex;
		width: clamp(100px, 12vw, 150px);
		aspect-ratio: 1;
		padding: 0.5rem;
		border: 1px solid var(--stroke);
		border-radius: 0.5rem;
		cursor: pointer;
		transition:
			border-color 120ms ease,
			background-color 120ms ease;

		&:focus-within {
			outline: 2px solid var(--danger);
		}

		&:hover {
			border-color: var(--white);
		}

		&.blocked {
			border-color: var(--danger);
			background-color: rgb(from var(--danger) r g b / 12%);
		}

		:global(.preview) {
			width: 100%;
		}
	}

	input {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		margin: 0;
		opacity: 0;
		cursor: pointer;
	}
</style>
