import { SvelteSet } from 'svelte/reactivity';
import { packImage, type ImageMatrix } from '../helpers/images';

const STORAGE_KEY = 'bit:chat:blocked-images';

class BlockedImagesService {
	public readonly images: Set<string> = new SvelteSet(loadBlockedImages());

	public isBlocked(image: ImageMatrix): boolean {
		return this.images.has(packImage(image));
	}

	public toggle(image: ImageMatrix): void {
		const packedImage = packImage(image);
		if (this.images.has(packedImage)) {
			this.images.delete(packedImage);
		} else {
			this.images.add(packedImage);
		}

		localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(this.images)));
	}
}

function loadBlockedImages(): string[] {
	const storedImages = localStorage.getItem(STORAGE_KEY);
	if (!storedImages) return [];

	try {
		const parsed: unknown = JSON.parse(storedImages);
		if (
			!Array.isArray(parsed) ||
			!parsed.every((image) => typeof image === 'string' && /^[A-Z0-5]{5}$/.test(image))
		) {
			throw new Error('Stored blocked images must be an array of packed image strings.');
		}

		return parsed;
	} catch (error) {
		console.error('Failed to load blocked images from local storage:', error);
		return [];
	}
}

export const blockedImagesService = new BlockedImagesService();
