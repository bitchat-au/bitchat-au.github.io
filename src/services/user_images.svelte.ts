import {
	areImagesEqual,
	COMMON_IMAGES,
	decodeCommonImages,
	encodeCommonImages,
	type ImageMatrix
} from '../helpers/images';

export const defaultImages: ImageMatrix[] = $state(loadDefaultImages());
export const userImages: ImageMatrix[] = $state(loadFromLocalStorage() ?? []);

export function addUserImage(image: ImageMatrix) {
	const exists = getAvailableImages().some((img) => areImagesEqual(img, image));
	if (exists) return false;

	userImages.push(image);
	saveToLocalStorage();
	return true;
}

export function removeUserImage(image: ImageMatrix) {
	const index = userImages.findIndex((img) => areImagesEqual(img, image));
	if (index !== -1) {
		userImages.splice(index, 1);
		saveToLocalStorage();
		return true;
	}

	return false;
}

export function getAvailableImages(): ImageMatrix[] {
	return [...defaultImages, ...userImages].filter(
		(image, index, images) =>
			images.findIndex((candidate) => areImagesEqual(candidate, image)) === index
	);
}

function loadDefaultImages(): ImageMatrix[] {
	if (typeof window !== 'undefined') {
		const params = new URLSearchParams(window.location.search);
		if (params.has('images')) {
			const images = decodeCommonImages(params.get('images') ?? '');
			const url = new URL(window.location.href);
			url.searchParams.delete('images');
			window.history.replaceState(window.history.state, '', url);
			if (images) {
				saveDefaultImages(images);
				return images;
			}
			console.warn('Ignoring invalid images URL parameter.');
		}
	}

	const storedImages = localStorage.getItem('defaultImages');
	if (storedImages) {
		const images = decodeCommonImages(storedImages);
		if (images) return images;
		console.warn('Ignoring invalid stored default images.');
	}

	return [COMMON_IMAGES.HAPPY, COMMON_IMAGES.SAD];
}

function saveDefaultImages(images: ImageMatrix[]) {
	localStorage.setItem('defaultImages', encodeCommonImages(images));
}

function saveToLocalStorage() {
	localStorage.setItem('userImages', JSON.stringify(userImages));
}

function loadFromLocalStorage() {
	const storedImages = localStorage.getItem('userImages');
	if (storedImages) {
		return JSON.parse(storedImages);
	}
}
